"""Budget service (Step 7): line items, derived totals, split, targets, legacy data, scores, isolation, export."""
import pytest
from sqlalchemy.exc import IntegrityError

from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories.errors import NotFoundError, ValidationError
from backend.app.scripts.seed import seed_demo
from backend.app.services import analysis_service, budget_service as bs, engine_adapter, export_service
from backend.app.services import income_service as inc
from backend.app.services.income_service import EarnerInput


@pytest.fixture()
def plan(db, alice):
    p = pr.create_portfolio(db, alice.id, name="Plan")
    inc.save_household(db, alice.id, p.id, household_type="single",
                       earners=[EarnerInput("60k", take_home_monthly=4000)])
    return p


def add(db, user, plan, name, category, amount, bucket="need", kind="fixed", frequency="monthly"):
    return bs.add_expense_item(db, user.id, plan.id, name=name, category=category, bucket=bucket, kind=kind,
                               amount=amount, frequency=frequency)


def full(db, user, plan):
    return pr.load_full_portfolio(db, user.id, plan.id)


def test_items_feed_the_ten_category_totals_the_engine_reads(db, alice, plan):
    add(db, alice, plan, "Rent", "housing", 1500)
    add(db, alice, plan, "Water", "housing", 90)
    add(db, alice, plan, "Groceries", "food", 100, kind="flexible", frequency="weekly")
    add(db, alice, plan, "Car insurance", "insurance", 600, frequency="semiannual")
    e = full(db, alice, plan).expenses
    assert (e.housing, e.food, e.insurance, e.entertainment) == (1590, 433.33, 100, 0)
    payload, _ = engine_adapter.portfolio_to_engine_payload(full(db, alice, plan))
    assert payload["monthly_expenses"] == pytest.approx(1590 + 433.33 + 100)


def test_editing_and_deleting_lines_updates_the_totals(db, alice, plan):
    add(db, alice, plan, "Rent", "housing", 1500)
    add(db, alice, plan, "Netflix", "subscriptions", 20, bucket="want")
    items = pr.list_items(db, alice.id, plan.id, "expense_item")
    rows = [dict(id=items[0].id, name="Rent", category="housing", bucket="need", kind="fixed", amount=1600, frequency="monthly")]
    result = bs.sync_expense_items(db, alice.id, plan.id, rows)                       # Netflix row left out = deleted
    assert (result.updated, result.deleted) == (1, 1)
    e = full(db, alice, plan).expenses
    assert (e.housing, e.subscriptions) == (1600, 0)


def test_needs_drive_the_essential_figure_and_debts_are_added(db, alice, plan):
    pr.add_item(db, alice.id, plan.id, "debt", name="Car loan", debt_type="auto_loan", balance=9000, apr=0.06, minimum_payment=300)
    add(db, alice, plan, "Rent", "housing", 1500)
    add(db, alice, plan, "Groceries", "food", 500, kind="flexible")
    add(db, alice, plan, "Dining out", "entertainment", 300, bucket="want", kind="flexible")
    payload, _ = engine_adapter.portfolio_to_engine_payload(full(db, alice, plan))
    assert payload["essential_monthly_expenses"] == 1500 + 500 + 300                   # needs + debt minimum
    assert payload["monthly_expenses"] == 1500 + 500 + 300 + 300                       # all spending + debt minimum


def test_tagging_a_line_as_a_need_changes_the_essential_figure(db, alice, plan):
    add(db, alice, plan, "Childcare", "education", 800)                                # defaults to a need when typed so
    payload, _ = engine_adapter.portfolio_to_engine_payload(full(db, alice, plan))
    assert payload["essential_monthly_expenses"] == 800
    add(db, alice, plan, "Daycare extras", "education", 200, bucket="want")
    payload, _ = engine_adapter.portfolio_to_engine_payload(full(db, alice, plan))
    assert payload["essential_monthly_expenses"] == 800                                # wants don't count


def test_the_manual_essential_override_still_wins(db, alice, plan):
    add(db, alice, plan, "Rent", "housing", 1500)
    bs.save_essential_override(db, alice.id, plan.id, 2500)
    payload, _ = engine_adapter.portfolio_to_engine_payload(full(db, alice, plan))
    assert payload["essential_monthly_expenses"] == 2500
    view = bs.get_budget(db, alice.id, plan.id)
    assert view.essential_override == 2500 and any("manually" in n for n in view.notes)
    bs.save_essential_override(db, alice.id, plan.id, 0)                              # 0 = automatic again
    payload, _ = engine_adapter.portfolio_to_engine_payload(full(db, alice, plan))
    assert payload["essential_monthly_expenses"] == 1500


def test_the_split_uses_household_take_home_debts_and_planned_savings(db, alice, plan):
    inc.save_household(db, alice.id, plan.id, household_type="dual", other_monthly_income=200, earners=[
        EarnerInput("60k", take_home_monthly=4000), EarnerInput("40k", take_home_monthly=2800)])
    pr.add_item(db, alice.id, plan.id, "debt", name="Loan", debt_type="auto_loan", balance=5000, apr=0.05, minimum_payment=250)
    pr.add_item(db, alice.id, plan.id, "cash_account", name="Rainy", account_type="savings", balance=0, monthly_contribution=150)
    pr.add_item(db, alice.id, plan.id, "investment_account", name="Roth", account_type="roth_ira", monthly_contribution=300)
    add(db, alice, plan, "Rent", "housing", 2000)
    add(db, alice, plan, "Fun", "entertainment", 600, bucket="want", kind="flexible")
    s = bs.get_budget(db, alice.id, plan.id).summary
    assert s.take_home == 4000 + 2800 + 200
    assert (s.needs, s.wants, s.leftover) == (2250, 600, 4150)
    assert s.debt_minimums == 250 and s.planned_savings == 450


def test_an_empty_plan_has_an_empty_budget(db, alice):
    p = pr.create_portfolio(db, alice.id, name="Empty")
    v = bs.get_budget(db, alice.id, p.id)
    assert v.items == [] and not v.from_legacy_totals and not v.summary.has_income and v.to_dict()["has_items"] is False


def test_plans_from_before_step_7_show_their_totals_as_lines_and_convert_without_changing_the_score(db):
    uid, pid = seed_demo(db)                                              # the demo stores category totals only
    before_payload, _ = engine_adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, uid, pid))
    assert pr.list_items(db, uid, pid, "expense_item") == []
    view = bs.get_budget(db, uid, pid)
    assert view.from_legacy_totals and all(i.id is None for i in view.items) and len(view.items) == 9
    needs = {i.category for i in view.items if i.bucket == "need"}
    assert needs == set(bs.B.NEED_CATEGORIES)
    # saving what the page shows stores real lines...
    rows = [dict(id=None, name=i.name, category=i.category, bucket=i.bucket, kind=i.kind, amount=i.amount,
                 frequency=i.frequency) for i in view.items]
    bs.sync_expense_items(db, uid, pid, rows)
    assert len(pr.list_items(db, uid, pid, "expense_item")) == 9 and not bs.get_budget(db, uid, pid).from_legacy_totals
    # ...and nothing the engine reads has moved
    after_payload, _ = engine_adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, uid, pid))
    for key in ("monthly_expenses", "essential_monthly_expenses", "net_monthly_income"):
        assert after_payload[key] == pytest.approx(before_payload[key]), key


def test_targets_are_saved_validated_and_enforced_by_the_database(db, alice, plan):
    assert bs.save_targets(db, alice.id, plan.id, needs_pct=60, wants_pct=15, savings_pct=25)
    t = bs.get_budget(db, alice.id, plan.id).summary.targets
    assert (t.needs, t.wants, t.savings) == (0.6, 0.15, 0.25)
    for bad in ((50, 30, 30), (110, -5, -5), (50, 30, 10)):
        with pytest.raises(ValidationError):
            bs.save_targets(db, alice.id, plan.id, needs_pct=bad[0], wants_pct=bad[1], savings_pct=bad[2])
    assert bs.get_budget(db, alice.id, plan.id).summary.targets.needs == 0.6          # failed saves changed nothing
    with pytest.raises(IntegrityError):                                               # bypassing the service is caught too
        pr.upsert_expenses(db, alice.id, plan.id, target_needs_pct=0.9)
    db.rollback()


def test_bad_lines_are_rejected(db, alice, plan):
    for fields in (dict(name="", category="housing", bucket="need", kind="fixed", amount=5, frequency="monthly"),
                   dict(name="x", category="yacht", bucket="need", kind="fixed", amount=5, frequency="monthly"),
                   dict(name="x", category="food", bucket="maybe", kind="fixed", amount=5, frequency="monthly"),
                   dict(name="x", category="food", bucket="need", kind="sometimes", amount=5, frequency="monthly"),
                   dict(name="x", category="food", bucket="need", kind="fixed", amount=-5, frequency="monthly"),
                   dict(name="x", category="food", bucket="need", kind="fixed", amount=5, frequency="daily")):
        with pytest.raises(ValidationError):
            bs.add_expense_item(db, alice.id, plan.id, **fields)
    assert pr.list_items(db, alice.id, plan.id, "expense_item") == []


def test_another_users_budget_is_invisible_and_untouched(db, alice, bob, plan):
    add(db, alice, plan, "Rent", "housing", 1500)
    for call in (lambda: bs.get_budget(db, bob.id, plan.id),
                 lambda: add(db, bob, plan, "Hack", "other", 1),
                 lambda: bs.sync_expense_items(db, bob.id, plan.id, []),
                 lambda: bs.save_targets(db, bob.id, plan.id, needs_pct=50, wants_pct=30, savings_pct=20),
                 lambda: bs.recompute_expense_totals(db, bob.id, plan.id)):
        with pytest.raises(NotFoundError):
            call()
    assert [i.name for i in pr.list_items(db, alice.id, plan.id, "expense_item")] == ["Rent"]
    assert full(db, alice, plan).expenses.housing == 1500


def test_export_and_plan_deletion_include_the_lines(db, alice, plan):
    add(db, alice, plan, "Rent", "housing", 1500)
    data = export_service.export_user_data(db, alice.id)["plans"][0]
    assert data["expense_items"][0]["name"] == "Rent" and data["expenses"]["target_needs_pct"] == 0.5
    pr.delete_portfolio(db, alice.id, plan.id)
    from backend.app.models import ExpenseItem
    assert db.query(ExpenseItem).count() == 0


def test_a_more_balanced_budget_scores_better(db):
    """The budget must flow through to the analysis: cutting wants raises the surplus and the score."""
    uid, pid = seed_demo(db)
    rows = [dict(id=None, name=i.name, category=i.category, bucket=i.bucket, kind=i.kind, amount=i.amount, frequency=i.frequency)
            for i in bs.get_budget(db, uid, pid).items]
    bs.sync_expense_items(db, uid, pid, rows)
    base = analysis_service.run_analysis(db, uid, pid, force=True)
    items = pr.list_items(db, uid, pid, "expense_item")
    ent = next(i for i in items if i.category == "entertainment")
    ent_id, ent_amount = ent.id, ent.amount
    bs.sync_expense_items(db, uid, pid, [dict(id=i.id, name=i.name, category=i.category, bucket=i.bucket, kind=i.kind,
                                              amount=(0 if i.id == ent_id else i.amount), frequency=i.frequency) for i in items])
    lean = analysis_service.run_analysis(db, uid, pid, force=True)
    assert lean.plan_summary["monthly_surplus"] == base.plan_summary["monthly_surplus"] + ent_amount
    assert lean.composite_score >= base.composite_score
