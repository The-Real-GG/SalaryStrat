import datetime
import math

import pytest

from backend.app.models import Debt
from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories import roth_ira_repository as iras
from backend.app.repositories.errors import NotFoundError, ValidationError
from backend.app.services import ira_service
from backend.app.services import portfolio_service as ps

NAN = float("nan")


def debt(name, balance, apr=0.1, payment=10, **extra):
    return {"id": None, "name": name, "debt_type": "other", "balance": balance, "apr": apr,
            "minimum_payment": payment, **extra}


@pytest.fixture()
def plan(db, alice):
    return pr.create_portfolio(db, alice.id)


# ----------------------------------------------------------------------------- sync_items
def test_add_update_delete_in_one_save(db, alice, plan):
    a = pr.add_item(db, alice.id, plan.id, "debt", name="A", debt_type="other", balance=100, apr=0.1, minimum_payment=5)
    b = pr.add_item(db, alice.id, plan.id, "debt", name="B", debt_type="other", balance=200, apr=0.1, minimum_payment=5)
    rows = [
        {**debt("A", 150), "id": a.id},         # edited
        debt("C", 300),                         # new
        # B is absent -> deleted
    ]
    result = ps.sync_items(db, alice.id, plan.id, "debt", rows)
    assert (result.added, result.updated, result.deleted) == (1, 1, 1)
    names = {d.name: d.balance for d in pr.list_items(db, alice.id, plan.id, "debt")}
    assert names == {"A": 150, "C": 300} and result.message() == "Saved: 1 added, 1 updated, 1 deleted."


def test_unchanged_rows_are_not_rewritten(db, alice, plan):
    a = pr.add_item(db, alice.id, plan.id, "debt", name="A", debt_type="other", balance=100, apr=0.1, minimum_payment=5)
    result = ps.sync_items(db, alice.id, plan.id, "debt", [{**debt("A", 100, 0.1, 5), "id": a.id}])
    assert not result.changed and result.message() == "No changes to save."


def test_dataframe_input_with_nan_cells(db, alice, plan):
    import pandas as pd
    df = pd.DataFrame([{"id": NAN, "name": "Card", "debt_type": "credit_card", "balance": 500.0, "apr": 0.2,
                        "minimum_payment": NAN, "remaining_term_months": NAN, "is_variable_rate": False}])
    result = ps.sync_items(db, alice.id, plan.id, "debt", df)
    saved = pr.list_items(db, alice.id, plan.id, "debt")[0]
    assert result.added == 1 and saved.minimum_payment == 0 and saved.remaining_term_months is None


def test_blank_new_rows_are_ignored(db, alice, plan):
    result = ps.sync_items(db, alice.id, plan.id, "debt", [{"id": None, "name": None, "balance": NAN}, {"name": "  "}])
    assert not result.changed


def test_cleared_number_cell_becomes_zero_but_cleared_name_is_an_error(db, alice, plan):
    a = pr.add_item(db, alice.id, plan.id, "debt", name="A", debt_type="other", balance=100, apr=0.1, minimum_payment=5)
    ps.sync_items(db, alice.id, plan.id, "debt", [{**debt("A", NAN), "id": a.id}])
    assert pr.get_item(db, alice.id, "debt", a.id).balance == 0
    with pytest.raises(ps.SyncError) as err:
        ps.sync_items(db, alice.id, plan.id, "debt", [{**debt(None, 5), "id": a.id}])
    assert "required" in err.value.errors[0]["message"].lower()


def test_all_or_nothing_with_every_error_reported(db, alice, plan):
    a = pr.add_item(db, alice.id, plan.id, "debt", name="A", debt_type="other", balance=100, apr=0.1, minimum_payment=5)
    rows = [{**debt("A", 999), "id": a.id}, debt("Bad", -5), debt("Worse", 10, debt_type="nope")]
    rows[2]["debt_type"] = "crypto"
    with pytest.raises(ps.SyncError) as err:
        ps.sync_items(db, alice.id, plan.id, "debt", rows)
    assert [e["row"] for e in err.value.errors] == [2, 3]
    assert pr.get_item(db, alice.id, "debt", a.id).balance == 100       # the valid edit was rolled back too
    assert len(pr.list_items(db, alice.id, plan.id, "debt")) == 1


def test_deletions_do_not_happen_if_any_row_is_invalid(db, alice, plan):
    a = pr.add_item(db, alice.id, plan.id, "debt", name="A", debt_type="other", balance=100, apr=0.1, minimum_payment=5)
    with pytest.raises(ps.SyncError):
        ps.sync_items(db, alice.id, plan.id, "debt", [debt("Bad", -1)])      # A absent AND a bad row
    assert len(pr.list_items(db, alice.id, plan.id, "debt")) == 1 and a.id


def test_cannot_edit_or_delete_another_users_rows_through_a_forged_table(db, alice, bob, plan):
    mine = pr.add_item(db, alice.id, plan.id, "debt", name="Mine", debt_type="other", balance=100, apr=0.1, minimum_payment=5)
    bob_plan = pr.create_portfolio(db, bob.id)
    with pytest.raises(ps.SyncError):                                   # Bob submits Alice's row id for his plan
        ps.sync_items(db, bob.id, bob_plan.id, "debt", [{**debt("Hacked", 1), "id": mine.id}])
    with pytest.raises(NotFoundError):                                  # ...or syncs Alice's plan outright
        ps.sync_items(db, bob.id, plan.id, "debt", [])
    assert pr.get_item(db, alice.id, "debt", mine.id).name == "Mine"


def test_percent_style_values_and_dates(db, alice, plan):
    ps.sync_items(db, alice.id, plan.id, "goal", [
        {"id": None, "name": "Trip", "target_amount": 3000, "current_amount": 0,
         "target_date": datetime.datetime(2028, 5, 1), "priority": 2, "category": "travel"}])
    assert str(pr.list_items(db, alice.id, plan.id, "goal")[0].target_date) == "2028-05-01"


def test_row_limit_is_enforced(db, alice, plan, monkeypatch):
    monkeypatch.setattr(pr, "MAX_ITEMS_PER_PORTFOLIO", 3)
    with pytest.raises(ps.SyncError):
        ps.sync_items(db, alice.id, plan.id, "debt", [debt(f"D{i}", 1) for i in range(5)])
    assert pr.list_items(db, alice.id, plan.id, "debt") == []


def test_unknown_columns_are_rejected(db, alice, plan):
    with pytest.raises(ps.SyncError):
        ps.sync_items(db, alice.id, plan.id, "debt", [{**debt("A", 1), "portfolio_id": 999}])


# ---------------------------------------------------------------------------- sync_holdings
def test_sync_holdings(db, alice, plan):
    acct = pr.add_item(db, alice.id, plan.id, "investment_account", name="401k", account_type="401K", balance=100)
    h = pr.add_holding(db, alice.id, acct.id, name="Idx", value=50, category="EQUITIES")
    result = ps.sync_holdings(db, alice.id, acct.id, [
        {"id": h.id, "name": "Idx", "ticker": None, "value": 75, "category": "equities", "is_employer_stock": False,
         "is_diversified": True},
        {"id": None, "name": "Bonds", "ticker": "BND", "value": 25, "category": "FIXED_INCOME",
         "is_employer_stock": False, "is_diversified": True}])
    assert (result.added, result.updated) == (1, 1)
    held = {x.name: (x.value, x.is_diversified) for x in pr.list_holdings(db, alice.id, acct.id)}
    assert held == {"Idx": (75, True), "Bonds": (25, True)}


def test_sync_holdings_requires_ownership(db, alice, bob, plan):
    acct = pr.add_item(db, alice.id, plan.id, "investment_account", name="401k", account_type="401K", balance=100)
    with pytest.raises(NotFoundError):
        ps.sync_holdings(db, bob.id, acct.id, [])


# -------------------------------------------------------------------------------- IRAs
TODAY = datetime.date(2026, 6, 15)


def make_ira(db, user, born="1990-01-01", opened="2015-01-01", **kw):
    return iras.create_ira(db, user.id, ira_type=kw.pop("ira_type", "roth"), owner_birthdate=born,
                           open_date=opened, **kw)


def test_status_and_limit_by_age(db, alice):
    young = make_ira(db, alice, born="1990-01-01")
    old = make_ira(db, alice, born="1970-01-01")
    assert ira_service.ira_status(young, TODAY)["annual_limit"] == 7500
    assert ira_service.ira_status(old, TODAY)["annual_limit"] == 8600           # 7,500 + 1,100 catch-up (50+)
    assert ira_service.ira_status(young, TODAY)["five_year_rule_met"] is True


def test_contributions_persist_and_respect_the_limit(db, alice):
    ira = make_ira(db, alice)
    ira_service.record_contribution(db, alice.id, ira.id, 3000, TODAY)
    ira_service.record_contribution(db, alice.id, ira.id, 4500, TODAY)
    with pytest.raises(ValidationError) as err:
        ira_service.record_contribution(db, alice.id, ira.id, 1, TODAY)
    assert "$0.00 left" in str(err.value)
    s = ira_service.ira_status(iras.get_ira(db, alice.id, ira.id), TODAY)
    assert s["ytd_contributions"] == 7500 and s["contributions_balance"] == 7500 and s["remaining_this_year"] == 0


def test_limit_is_shared_across_all_of_a_users_iras(db, alice):
    roth, trad = make_ira(db, alice), make_ira(db, alice, ira_type="traditional")
    ira_service.record_contribution(db, alice.id, roth.id, 5000, TODAY)
    with pytest.raises(ValidationError):
        ira_service.record_contribution(db, alice.id, trad.id, 3000, TODAY)       # 8,000 > 7,500 combined
    ira_service.record_contribution(db, alice.id, trad.id, 2500, TODAY)


def test_ytd_resets_in_a_new_year(db, alice):
    ira = make_ira(db, alice)
    ira_service.record_contribution(db, alice.id, ira.id, 7500, TODAY)
    next_year = datetime.date(2027, 1, 5)
    assert ira_service.ira_status(iras.get_ira(db, alice.id, ira.id), next_year)["ytd_contributions"] == 0
    ira_service.record_contribution(db, alice.id, ira.id, 1000, next_year)
    assert iras.get_ira(db, alice.id, ira.id).ytd_contributions == 1000


@pytest.mark.parametrize("amount", [0, -5, math.nan, True, "100", None])
def test_bad_contribution_amounts(db, alice, amount):
    ira = make_ira(db, alice)
    with pytest.raises(ValidationError):
        ira_service.record_contribution(db, alice.id, ira.id, amount, TODAY)


def test_cannot_contribute_to_someone_elses_ira(db, alice, bob):
    ira = make_ira(db, alice)
    with pytest.raises(NotFoundError):
        ira_service.record_contribution(db, bob.id, ira.id, 100, TODAY)


def test_withdrawal_simulation(db, alice):
    roth = make_ira(db, alice, contributions_balance=10000, earnings_balance=2000)
    assert "Tax-Free" in ira_service.simulate_withdrawal(roth, 5000, TODAY)["status"]
    assert "Non-Qualified" in ira_service.simulate_withdrawal(roth, 11000, TODAY)["status"]     # touches earnings, under 59.5
    trad = make_ira(db, alice, ira_type="traditional", contributions_balance=1000)
    assert "10% early-withdrawal penalty" in ira_service.simulate_withdrawal(trad, 500, TODAY)["status"]
    retired = make_ira(db, alice, ira_type="traditional", born="1950-01-01", contributions_balance=1000)
    assert ira_service.simulate_withdrawal(retired, 500, TODAY)["status"] == "Taxable income"
    with pytest.raises(ValidationError):
        ira_service.simulate_withdrawal(roth, 999999, TODAY)
    assert iras.get_ira(db, alice.id, roth.id).contributions_balance == 10000       # nothing was changed
