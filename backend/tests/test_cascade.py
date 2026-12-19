"""Savings cascade engine (Step 8): order, caps, eligibility, tax saved, money conservation."""
import pytest

from backend.app.financial_engine import tax
from backend.app.financial_engine.cascade import CascadeInput, DebtLine, EarnerPlan, build_cascade


def you(**kw):
    base = dict(name="You", annual_gross=120_000, annual_base=120_000, age=35, has_workplace_plan=True,
                match_rate=0.5, match_cap=0.06, current_deferral_monthly=0)
    base.update(kw)
    return EarnerPlan(**base)


def run(monthly, earners=None, **kw):
    return build_cascade(CascadeInput(monthly, earners or [you()], kw.pop("status", "single"), kw.pop("year", 2026), **kw))


def by_key(r, key, owner=None):
    return [s for s in r.steps if s.key == key and (owner is None or s.owner == owner)]


def test_money_is_conserved_and_never_negative():
    for m in (0, 1, 300, 1_500, 4_000, 12_000, 40_000):
        r = run(m, hsa_coverage="self", debts=[DebtLine("Card", 6_000, 0.22)])
        assert sum(s.monthly for s in r.steps) == pytest.approx(m, abs=0.05)
        assert all(s.monthly >= 0 for s in r.steps)


def test_order_is_match_then_debt_then_hsa_then_ira_then_401k_then_taxable():
    r = run(10_000, hsa_coverage="self", debts=[DebtLine("Card", 12_000, 0.22)])
    order = [s.key for s in r.steps]
    assert order == ["match", "debt", "hsa", "roth_ira", "k401", "taxable"]


def test_small_amounts_go_to_the_match_first():
    r = run(300)
    match = by_key(r, "match")[0]
    assert match.monthly == 300 and match.status == "partial"
    assert all(s.monthly == 0 for s in r.steps if s.key != "match")


def test_full_match_is_cap_times_base_pay_and_the_free_money_is_reported():
    m = by_key(run(5_000), "match")[0]
    assert m.monthly == 600                                              # 6% of 120,000 / 12
    assert m.employer_match_annual == pytest.approx(7_200 * 0.5) and m.status == "funded"


def test_match_never_exceeds_the_deferral_limit():
    big = you(annual_gross=2_000_000, annual_base=2_000_000)
    m = by_key(run(50_000, [big]), "match")[0]
    assert m.monthly * 12 <= tax.k401_limit(2026, 35) + 0.1


def test_high_interest_debt_only_counts_at_8_percent_or_more():
    r = run(5_000, debts=[DebtLine("Student", 20_000, 0.05), DebtLine("Card", 2_400, 0.2399)])
    d = by_key(r, "debt")[0]
    assert d.monthly == 200 and d.status == "funded" and "Card" in d.why
    none = by_key(run(5_000, debts=[DebtLine("Student", 20_000, 0.05)]), "debt")[0]
    assert none.status == "not_eligible" and none.monthly == 0


def test_hsa_needs_coverage_and_uses_the_family_limit_and_catch_up():
    assert by_key(run(5_000), "hsa")[0].status == "not_eligible"
    s = by_key(run(5_000, [you(age=56)], hsa_coverage="self"), "hsa")[0]
    assert s.annual_limit == 5_400
    fam = by_key(run(5_000, [you(age=40), you(name="Partner", age=57)] if False else [you(age=40)], hsa_coverage="family"), "hsa")[0]
    assert fam.annual_limit == 8_750


def test_roth_limit_phases_out_with_income_and_switches_to_backdoor():
    r = run(3_000, [you(annual_gross=160_000, annual_base=160_000)])
    roth = by_key(r, "roth_ira")[0]
    assert 0 < roth.annual_limit < 7_500 and "reduces your limit" in roth.why
    rich = run(3_000, [you(annual_gross=400_000, annual_base=400_000)])
    assert by_key(rich, "roth_ira") == [] and by_key(rich, "backdoor_roth")[0].annual_limit == 7_500
    assert "pro-rata" in by_key(rich, "backdoor_roth")[0].why


def test_pretax_401k_contributions_lower_magi_and_can_restore_roth_room():
    plain = run(3_000, [you(annual_gross=170_000, annual_base=170_000)])
    deferring = run(3_000, [you(annual_gross=170_000, annual_base=170_000, current_deferral_monthly=1_500)])
    assert by_key(plain, "roth_ira") == []
    assert by_key(deferring, "roth_ira")[0].annual_limit > 0


def test_401k_step_counts_what_the_match_step_already_used():
    r = run(6_000)
    k = by_key(r, "k401")[0]
    assert k.annual_limit == pytest.approx(24_500 - 7_200)
    assert by_key(r, "match")[0].monthly * 12 + k.monthly * 12 <= 24_500 + 0.05


def test_pretax_vs_roth_recommendation_follows_the_bracket():
    low = run(6_000, [you(annual_gross=60_000, annual_base=60_000)])
    assert by_key(low, "k401")[0].tax_saved_annual == 0 and "Roth" in by_key(low, "k401")[0].why
    high = run(6_000, [you(annual_gross=250_000, annual_base=250_000)], state_rate=0.05)
    k = by_key(high, "k401")[0]
    assert k.tax_saved_annual == pytest.approx(k.annual * (high.marginal_rate + 0.05), abs=0.05) and "traditional (pre-tax)" in k.why


def test_catch_up_ages_raise_the_401k_cap():
    assert by_key(run(9_000, [you(age=62)]), "k401")[0].annual_limit == pytest.approx(24_500 + 11_250 - 7_200)


def test_leftover_goes_to_taxable_only_after_everything_else_is_full():
    r = run(20_000, hsa_coverage="self")
    t = by_key(r, "taxable")[0]
    assert t.monthly > 0
    for key in ("match", "hsa", "roth_ira", "k401"):
        assert all(s.status == "funded" for s in by_key(r, key))


def test_dual_income_gets_two_of_each_personal_step():
    r = build_cascade(CascadeInput(8_000, [you(), you(name="Partner", annual_gross=80_000, annual_base=80_000)],
                                   "married_joint", 2026))
    assert len(by_key(r, "match")) == 2 and len(by_key(r, "k401")) == 2 and len(by_key(r, "roth_ira")) == 2
    assert r.magi_estimate == 200_000 and sum(s.monthly for s in r.steps) == pytest.approx(8_000, abs=0.05)


def test_no_workplace_plan_means_no_match_or_401k_steps_money():
    r = run(2_000, [you(has_workplace_plan=False)])
    assert by_key(r, "match") == [] and by_key(r, "k401")[0].status == "not_eligible"
    assert by_key(r, "roth_ira")[0].monthly > 0


def test_current_contributions_are_reported_beside_the_plan():
    r = run(1_000, [you(current_deferral_monthly=400)], current_ira_monthly=100, current_hsa_monthly=50, hsa_coverage="self")
    assert by_key(r, "match")[0].current_monthly == 400 and by_key(r, "match")[0].change_monthly == 200
    assert by_key(r, "roth_ira")[0].current_monthly == 100 and by_key(r, "hsa")[0].current_monthly == 50


def test_bad_inputs():
    for bad in (lambda: run(-1), lambda: run(float("nan")), lambda: build_cascade(CascadeInput(100, [], "single", 2026)),
                lambda: build_cascade(CascadeInput(100, [you(), you(name="P")], "single", 2026))):
        with pytest.raises(tax.TaxError):
            bad()
    assert run(0).steps and all(s.monthly == 0 for s in run(0).steps)


def test_2027_uses_2027_limits():
    assert by_key(run(9_000, year=2027), "k401")[0].annual_limit == pytest.approx(25_500 - 7_200)
