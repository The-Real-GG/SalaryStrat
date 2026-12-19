"""Cascade service (Step 8): inputs come from the plan, blanks are derived, isolation, estimates use real tax rules."""
import pytest

from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories.errors import NotFoundError, ValidationError
from backend.app.scripts.seed import seed_demo
from backend.app.services import budget_service, cascade_service as cs, engine_adapter
from backend.app.services import income_service as inc
from backend.app.services.income_service import EarnerInput


@pytest.fixture()
def plan(db, alice):
    p = pr.create_portfolio(db, alice.id, name="Plan")
    inc.save_household(db, alice.id, p.id, household_type="single", earners=[EarnerInput("120k", take_home_monthly=7000)])
    return p


def key_steps(view, key):
    return [s for s in view.result.steps if s.key == key]


def test_no_income_gives_a_helpful_message_not_a_crash(db, alice):
    p = pr.create_portfolio(db, alice.id, name="Empty")
    v = cs.get_cascade(db, alice.id, p.id)
    assert v.result is None and "income" in v.problem


def test_default_amount_is_what_the_budget_leaves_for_saving(db, alice, plan):
    budget_service.add_expense_item(db, alice.id, plan.id, name="Rent", category="housing", bucket="need", kind="fixed",
                                    amount=2500, frequency="monthly")
    v = cs.get_cascade(db, alice.id, plan.id)
    assert v.default_monthly == pytest.approx(7000 - 2500) and v.monthly == v.default_monthly
    assert sum(s.monthly for s in v.result.steps) == pytest.approx(4500, abs=0.05)
    over = cs.get_cascade(db, alice.id, plan.id, monthly=900)
    assert sum(s.monthly for s in over.result.steps) == pytest.approx(900, abs=0.05) and over.default_monthly == v.default_monthly


def test_blank_profile_is_derived_from_the_plan(db, alice, plan):
    pr.add_item(db, alice.id, plan.id, "investment_account", name="Work 401k", account_type="401K", balance=10_000,
                monthly_contribution=500, employer_match_rate=0.5, employer_match_cap=0.06)
    pr.add_item(db, alice.id, plan.id, "investment_account", name="Roth", account_type="ROTH_IRA", balance=1_000,
                monthly_contribution=250)
    pr.add_item(db, alice.id, plan.id, "pre_tax_contribution", name="HSA", monthly_amount=100, category="hsa")
    e = cs.get_cascade(db, alice.id, plan.id).profile.earners[0]
    assert (e.has_plan, e.match_rate, e.match_cap, e.deferral_monthly) == (True, 0.5, 0.06, 500)
    assert {"has_plan", "match_rate", "match_cap", "deferral"} <= e.auto
    v = cs.get_cascade(db, alice.id, plan.id)
    assert v.profile.current_ira_monthly == 250 and v.profile.current_hsa_monthly == 100
    # take-home was typed in, so payroll deferrals are extra savings capacity
    base = budget_service.get_budget(db, alice.id, plan.id).summary.leftover
    assert v.default_monthly == pytest.approx(base + 500 + 100)


def test_typed_profile_overrides_the_plan_and_none_goes_back_to_auto(db, alice, plan):
    cs.save_profile(db, alice.id, plan.id, has_plan_1=True, match_rate_1=1.0, match_cap_1=0.03, deferral_1=0, age_1=62,
                    hsa_coverage="family", state_tax_rate=0.04, tax_year=2027)
    v = cs.get_cascade(db, alice.id, plan.id, monthly=6000)
    e = v.profile.earners[0]
    assert (e.age, e.match_rate, e.match_cap) == (62, 1.0, 0.03) and not e.auto & {"age", "match_rate"}
    assert v.profile.year == 2027 and v.result.tax_year == 2027 and v.profile.hsa_coverage == "family"
    assert key_steps(v, "match")[0].monthly == pytest.approx(0.03 * 120_000 / 12)
    assert key_steps(v, "k401")[0].annual_limit == pytest.approx(25_500 + 11_750 - 3_600)
    cs.save_profile(db, alice.id, plan.id, match_rate_1=None, age_1=None)
    e2 = cs.get_cascade(db, alice.id, plan.id).profile.earners[0]
    assert e2.match_rate == 0 and {"match_rate", "age"} <= e2.auto


def test_age_falls_back_to_the_account_profile(db, alice, plan):
    alice.age = 52
    db.flush()
    assert cs.get_cascade(db, alice.id, plan.id).profile.earners[0].age == 52


def test_future_year_falls_back_to_latest_data_with_a_note(db, alice, plan):
    cs.save_profile(db, alice.id, plan.id, tax_year=2031)
    v = cs.get_cascade(db, alice.id, plan.id, monthly=1000)
    assert v.profile.year == 2027 and any("2031" in n for n in v.notes)


def test_dual_income_is_a_joint_household(db, alice):
    p = pr.create_portfolio(db, alice.id, name="Couple")
    inc.save_household(db, alice.id, p.id, household_type="dual",
                       earners=[EarnerInput("100k", take_home_monthly=6000), EarnerInput("70k", take_home_monthly=4200)])
    v = cs.get_cascade(db, alice.id, p.id, monthly=5000)
    assert v.status == "married_joint" and len(v.profile.earners) == 2 and v.profile.earners[1].name == "Partner"
    assert len(key_steps(v, "roth_ira")) == 2 and any("married couple filing jointly" in n for n in v.notes)
    assert v.result.magi_estimate == 170_000


def test_bad_monthly_amounts_are_refused(db, alice, plan):
    for bad in (-1, float("nan"), True, "100", 10 ** 9):
        with pytest.raises(ValidationError):
            cs.get_cascade(db, alice.id, plan.id, monthly=bad)


def test_profile_validation_and_ownership(db, alice, bob, plan):
    for bad in (dict(state_tax_rate=0.5), dict(hsa_coverage="gold"), dict(age_1=5), dict(match_cap_1=2), dict(tax_year=1900),
                dict(portfolio_id=1), dict(has_plan_1="yes")):
        with pytest.raises(ValidationError):
            cs.save_profile(db, alice.id, plan.id, **bad)
    with pytest.raises(NotFoundError):
        cs.save_profile(db, bob.id, plan.id, state_tax_rate=0.01)
    with pytest.raises(NotFoundError):
        cs.get_cascade(db, bob.id, plan.id)


def test_estimated_take_home_uses_the_chosen_year_and_state_rate(db, alice):
    p = pr.create_portfolio(db, alice.id, name="Est")
    inc.save_household(db, alice.id, p.id, household_type="single", earners=[EarnerInput("60k")])
    h = inc.get_household(db, alice.id, p.id)
    assert h.earners[0].take_home_monthly == pytest.approx(4199.17, abs=0.01) and h.tax_year == 2026
    note = inc.estimate_note(h)
    assert "estimated from salary" in note and "2026 federal tax rules" in note
    cs.save_profile(db, alice.id, p.id, state_tax_rate=0.05)
    assert inc.get_household(db, alice.id, p.id).earners[0].take_home_monthly == pytest.approx(4199.17 - 250, abs=0.01)
    cs.save_profile(db, alice.id, p.id, tax_year=2027)
    assert inc.get_household(db, alice.id, p.id).tax_year == 2027


def test_estimated_dual_household_is_taxed_jointly_and_typed_pay_is_kept(db, alice):
    p = pr.create_portfolio(db, alice.id, name="Couple")
    inc.save_household(db, alice.id, p.id, household_type="dual",
                       earners=[EarnerInput("90k"), EarnerInput("30k", take_home_monthly=2000)])
    h = inc.get_household(db, alice.id, p.id)
    assert h.earners[1].take_home_monthly == 2000 and not h.earners[1].take_home_estimated
    assert h.earners[0].take_home_estimated and h.household_type == "dual"
    note = inc.estimate_note(h)
    assert "You" in note and "Partner" not in note


def test_cascade_leaves_the_score_untouched(db, alice, plan):
    before = engine_adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, plan.id))
    cs.save_profile(db, alice.id, plan.id, hsa_coverage="self", state_tax_rate=0.05)
    cs.get_cascade(db, alice.id, plan.id)
    assert engine_adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, plan.id)) == before


def test_demo_data_runs_through_the_cascade(db):
    uid, pid = seed_demo(db)
    v = cs.get_cascade(db, uid, pid)
    assert v.result is not None and v.result.tax_saved_annual >= 0
    assert sum(s.monthly for s in v.result.steps) == pytest.approx(v.monthly, abs=0.05)
