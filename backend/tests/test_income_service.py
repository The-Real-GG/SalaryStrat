"""Single and dual-income households (Step 6): saving, totals, estimates, isolation, legacy data, export."""
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.app.models import IncomeEarner
from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories.errors import NotFoundError, ValidationError
from backend.app.scripts.seed import seed_demo
from backend.app.services import analysis_service, engine_adapter, export_service
from backend.app.services import income_service as inc
from backend.app.services.income_service import EarnerInput


@pytest.fixture()
def plan(db, alice):
    return pr.create_portfolio(db, alice.id, name="Plan")


def save(db, user, plan, htype="single", earners=None, other=0.0):
    return inc.save_household(db, user.id, plan.id, household_type=htype, other_monthly_income=other,
                              earners=earners or [EarnerInput("85k", take_home_monthly=5200)])


def test_single_income_stores_the_earner_and_the_totals_the_engine_reads(db, alice, plan):
    result = save(db, alice, plan, earners=[EarnerInput("85k", annual_bonus=6000, take_home_monthly=5200)], other=150)
    h = result.household
    assert (h.household_type, len(h.earners)) == ("single", 1)
    assert h.earners[0].annual_base_gross == 85000 and h.monthly_take_home == 5350
    row = pr.load_full_portfolio(db, alice.id, plan.id).income
    assert (row.gross_monthly_income, row.net_monthly_income, row.other_monthly_income, row.annual_bonus,
            row.household_type) == (7083.33, 5200, 150, 6000, "single")
    payload, _ = engine_adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, plan.id))
    assert payload["annual_gross_income"] == pytest.approx(85000 + 6000, abs=0.1)
    assert payload["net_monthly_income"] == 5350


@pytest.mark.parametrize("text, hours, weeks, annual", [
    ("$25/hr", 40, 52, 52000), ("$25/hr", 30, 48, 36000), ("$3,000 biweekly", 40, 52, 78000),
    ("$3,500 semimonthly", 40, 52, 84000), ("$1,500 a week", 40, 52, 78000), ("$7,000/mo", 40, 52, 84000)])
def test_every_pay_style_lands_on_the_right_annual_figure(db, alice, plan, text, hours, weeks, annual):
    h = save(db, alice, plan, earners=[EarnerInput(text, hours_per_week=hours, weeks_per_year=weeks)]).household
    assert h.earners[0].annual_base_gross == annual
    assert h.monthly_base_gross == pytest.approx(annual / 12, abs=0.01)


def test_two_incomes_are_added_together(db, alice, plan):
    h = save(db, alice, plan, "dual", [EarnerInput("85k", take_home_monthly=5200, annual_bonus=5000),
                                       EarnerInput("$30/hr", label="Jordan", take_home_monthly=3600)], other=100).household
    assert [e.position for e in h.earners] == [1, 2] and h.earners[1].display_name == "Jordan"
    assert h.annual_gross == 85000 + 5000 + 62400
    assert h.monthly_take_home == 5200 + 3600 + 100
    full = pr.load_full_portfolio(db, alice.id, plan.id)
    assert full.income.household_type == "dual" and len(full.earners) == 2
    assert full.income.gross_monthly_income == pytest.approx((85000 + 62400) / 12, abs=0.01)
    assert full.income.net_monthly_income == 8800 and full.income.annual_bonus == 5000
    assert h.share(h.earners[1]) == pytest.approx(62400 / 152400)


def test_switching_back_to_single_removes_the_partner_and_their_pay(db, alice, plan):
    save(db, alice, plan, "dual", [EarnerInput("85k", take_home_monthly=5200), EarnerInput("60k", take_home_monthly=3500)])
    h = save(db, alice, plan, "single", [EarnerInput("85k", take_home_monthly=5200), EarnerInput("999k")]).household
    assert len(h.earners) == 1 and h.annual_gross == 85000                 # extra input ignored, not stored
    assert [e.position for e in pr.list_earners(db, alice.id, plan.id)] == [1]
    assert pr.load_full_portfolio(db, alice.id, plan.id).income.net_monthly_income == 5200


def test_unknown_take_home_is_estimated_and_flagged(db, alice, plan):
    h = save(db, alice, plan, earners=[EarnerInput("85k")]).household
    e = h.earners[0]
    assert e.take_home_estimated and 0 < e.take_home_monthly < 85000 / 12 and h.uses_estimate
    _, notes = engine_adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, plan.id))
    assert any("estimated" in n and "You" in n for n in notes)
    h2 = save(db, alice, plan, earners=[EarnerInput("85k", take_home_monthly=5300)]).household
    assert not h2.uses_estimate and h2.earners[0].take_home_monthly == 5300
    _, notes2 = engine_adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, plan.id))
    assert not any("estimated from salary" in n for n in notes2)


def test_only_the_estimated_person_is_named_in_the_note(db, alice, plan):
    save(db, alice, plan, "dual", [EarnerInput("85k", take_home_monthly=5200), EarnerInput("60k", label="Sam")])
    _, notes = engine_adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, plan.id))
    note = next(n for n in notes if "estimated" in n)
    assert "Sam" in note and "You" not in note


@pytest.mark.parametrize("earners, htype, message", [
    ([EarnerInput("lots")], "single", "You:"),
    ([EarnerInput("85-95k")], "single", "range"),
    ([EarnerInput("85k", take_home_monthly=9000)], "single", "take-home"),
    ([EarnerInput("85k", hours_per_week=120)], "single", "hours per week"),
    ([EarnerInput("85k", weeks_per_year=60)], "single", "weeks"),
    ([EarnerInput("85k", annual_bonus=-1)], "single", "bonus"),
    ([EarnerInput("900m")], "single", "typo"),
    ([EarnerInput("85k"), EarnerInput("")], "dual", "Partner: enter a pay amount"),
    ([EarnerInput("85k")], "dual", "needs 2"),
    ([EarnerInput("85k")], "triple", "household_type"),
])
def test_bad_input_is_rejected_with_a_clear_message_and_saves_nothing(db, alice, plan, earners, htype, message):
    save(db, alice, plan, earners=[EarnerInput("50k", take_home_monthly=3000)])
    with pytest.raises(ValidationError, match=f"(?i){message}"):
        inc.save_household(db, alice.id, plan.id, household_type=htype, earners=earners)
    assert [(e.pay_amount, e.take_home_monthly) for e in pr.list_earners(db, alice.id, plan.id)] == [(50000, 3000)]
    assert pr.load_full_portfolio(db, alice.id, plan.id).income.net_monthly_income == 3000


def test_errors_name_the_partner_by_label(db, alice, plan):
    with pytest.raises(ValidationError, match="Jordan: .*range"):
        save(db, alice, plan, "dual", [EarnerInput("85k"), EarnerInput("20-30/hr", label="Jordan")])


def test_clearing_the_pay_of_a_single_earner_zeroes_income(db, alice, plan):
    save(db, alice, plan)
    h = save(db, alice, plan, earners=[EarnerInput("")]).household
    assert h.annual_gross == 0 and h.monthly_take_home == 0 and not h.uses_estimate


def test_warnings_come_back_with_the_save_message(db, alice, plan):
    result = save(db, alice, plan, earners=[EarnerInput("85")])
    assert result.warnings and "looks very low" in result.message()


def test_plans_saved_before_step_6_still_show_their_income_and_convert_on_first_save(db, alice, plan):
    pr.upsert_income(db, alice.id, plan.id, gross_monthly_income=6000, net_monthly_income=4500, annual_bonus=1200)
    assert pr.list_earners(db, alice.id, plan.id) == []
    h = inc.get_household(db, alice.id, plan.id)
    assert h.from_legacy_totals and h.annual_gross == 6000 * 12 + 1200 and h.monthly_take_home == 4500
    assert not h.uses_estimate and h.earners[0].pay_text == "$6,000 per month"
    # the analysis uses the old totals exactly as before
    payload, notes = engine_adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, plan.id))
    assert payload["net_monthly_income"] == 4500 and not any("estimated" in n for n in notes)
    # saving what the page shows keeps the numbers identical and stores a real earner
    save(db, alice, plan, earners=[EarnerInput(h.earners[0].pay_text, annual_bonus=1200, take_home_monthly=4500)])
    assert not inc.get_household(db, alice.id, plan.id).from_legacy_totals
    assert pr.load_full_portfolio(db, alice.id, plan.id).income.gross_monthly_income == 6000


def test_an_empty_plan_has_no_earners(db, alice, plan):
    h = inc.get_household(db, alice.id, plan.id)
    assert h.earners == [] and h.annual_gross == 0 and h.monthly_take_home == 0 and h.household_type == "single"


def test_another_users_plan_is_invisible_and_untouched(db, alice, bob, plan):
    save(db, alice, plan)
    with pytest.raises(NotFoundError):
        inc.save_household(db, bob.id, plan.id, household_type="single", earners=[EarnerInput("1k")])
    for call in (lambda: pr.list_earners(db, bob.id, plan.id), lambda: pr.upsert_earner(db, bob.id, plan.id, 1, pay_amount=1),
                 lambda: pr.delete_earner(db, bob.id, plan.id, 1), lambda: inc.get_household(db, bob.id, plan.id)):
        with pytest.raises(NotFoundError):
            call()
    assert pr.list_earners(db, alice.id, plan.id)[0].pay_amount == 85000


def test_repository_rules(db, alice, plan):
    for bad in (0, 3, True):
        with pytest.raises(ValidationError):
            pr.upsert_earner(db, alice.id, plan.id, bad, pay_amount=1000, pay_basis="year")
    for bad_fields in ({"pay_basis": "decade"}, {"pay_amount": -5}, {"hours_per_week": 0}, {"weeks_per_year": 53},
                       {"portfolio_id": 999}, {"id": 5}, {"position": 2}):
        with pytest.raises(ValidationError):
            pr.upsert_earner(db, alice.id, plan.id, 1, **bad_fields)
    pr.upsert_earner(db, alice.id, plan.id, 1, pay_amount=1000, pay_basis="month")
    pr.upsert_earner(db, alice.id, plan.id, 1, pay_amount=2000)                      # updates, never duplicates
    assert [e.pay_amount for e in pr.list_earners(db, alice.id, plan.id)] == [2000]
    assert pr.delete_earner(db, alice.id, plan.id, 1) is True and pr.delete_earner(db, alice.id, plan.id, 1) is False


def test_the_database_itself_refuses_a_third_or_duplicate_earner(db, alice, plan):
    db.add(IncomeEarner(portfolio_id=plan.id, position=1, pay_amount=1, pay_basis="year", annual_bonus=0)); db.flush()
    db.add(IncomeEarner(portfolio_id=plan.id, position=1, pay_amount=1, pay_basis="year", annual_bonus=0))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_deleting_a_plan_removes_its_earners_and_account_export_includes_them(db, alice, plan):
    save(db, alice, plan, "dual", [EarnerInput("85k"), EarnerInput("60k")])
    data = export_service.export_user_data(db, alice.id)
    earners = data["plans"][0]["income_earners"]
    assert [e["position"] for e in earners] == [1, 2] and earners[1]["pay_amount"] == 60000
    pr.delete_portfolio(db, alice.id, plan.id)
    assert db.scalars(select(IncomeEarner)).all() == []


def test_a_household_with_two_incomes_scores_differently_from_one(db):
    """The whole point: the same plan with a second paycheck must flow through to the score."""
    uid, pid = seed_demo(db)
    one = analysis_service.run_analysis(db, uid, pid, force=True)
    inc.save_household(db, uid, pid, household_type="dual", other_monthly_income=200, earners=[
        EarnerInput("7500 a month", annual_bonus=5000, take_home_monthly=5600),
        EarnerInput("$30/hr", take_home_monthly=3600, label="Alex")])
    two = analysis_service.run_analysis(db, uid, pid, force=True)
    assert two.composite_score > one.composite_score
    assert two.plan_summary["monthly_surplus"] == one.plan_summary["monthly_surplus"] + 3600


def test_the_demo_data_goes_through_the_new_path_without_changing_its_numbers(db):
    uid, pid = seed_demo(db)
    h = inc.get_household(db, uid, pid)
    assert not h.from_legacy_totals and h.annual_gross == 7500 * 12 + 5000 and h.monthly_take_home == 5800
    assert analysis_service.run_analysis(db, uid, pid).plan_summary["monthly_surplus"] == 960
