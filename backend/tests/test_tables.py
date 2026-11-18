"""The glue between st.data_editor and the database: table <-> rows, percent scaling, edits."""
import datetime

import pandas as pd
import pytest

from backend.app.repositories import portfolio_repository as pr
from backend.app.services.portfolio_service import sync_items
from frontend.tables import Col, from_frame, to_frame

DEBT_COLS = [Col("name", "Debt", "text"), Col("debt_type", "Type", "select", (("credit_card", "Credit card"), ("other", "Other"))),
             Col("balance", "Balance", "money"), Col("apr", "APR %", "percent"),
             Col("minimum_payment", "Min", "money"), Col("remaining_term_months", "Months", "int"),
             Col("is_variable_rate", "Variable", "bool")]


@pytest.fixture()
def plan(db, alice):
    return pr.create_portfolio(db, alice.id)


def test_percent_columns_display_as_percent_and_round_trip(db, alice, plan):
    pr.add_item(db, alice.id, plan.id, "debt", name="Visa", debt_type="credit_card", balance=4200, apr=0.2399, minimum_payment=120)
    frame = to_frame(pr.list_items(db, alice.id, plan.id, "debt"), DEBT_COLS)
    assert frame.loc[0, "apr"] == pytest.approx(23.99)                     # shown as a percent
    assert from_frame(frame, DEBT_COLS)[0]["apr"] == pytest.approx(0.2399)  # stored as a fraction


def test_empty_table_has_the_right_shape(db, alice, plan):
    frame = to_frame([], DEBT_COLS)
    assert list(frame.columns) == ["id"] + [c.name for c in DEBT_COLS] + ["_remove"] and len(frame) == 0
    assert str(frame["balance"].dtype) == "float64" and str(frame["is_variable_rate"].dtype) == "bool"


def test_simulated_editing_session(db, alice, plan):
    """Edit a cell, delete a row, add a row: exactly what st.data_editor hands back."""
    a = pr.add_item(db, alice.id, plan.id, "debt", name="Visa", debt_type="credit_card", balance=4200, apr=0.2399, minimum_payment=120)
    pr.add_item(db, alice.id, plan.id, "debt", name="Old loan", debt_type="other", balance=900, apr=0.05, minimum_payment=50)
    frame = to_frame(pr.list_items(db, alice.id, plan.id, "debt"), DEBT_COLS)

    frame.loc[0, "balance"] = 3900.0                         # edit
    frame.loc[0, "apr"] = 21.5                               # edit a percent cell
    frame.loc[1, "_remove"] = True                           # tick "Remove" on the second row
    frame.loc[len(frame)] = {"id": float("nan"), "name": "Car", "debt_type": "other", "balance": 12000.0, "apr": 6.5,
                             "minimum_payment": 300.0, "remaining_term_months": 40.0, "is_variable_rate": False,
                             "_remove": False}   # a new row (the real UI adds rows through its own form)

    result = sync_items(db, alice.id, plan.id, "debt", from_frame(frame, DEBT_COLS))
    assert (result.added, result.updated, result.deleted) == (1, 1, 1)
    debts = {d.name: d for d in pr.list_items(db, alice.id, plan.id, "debt")}
    assert set(debts) == {"Visa", "Car"}
    assert debts["Visa"].balance == 3900 and debts["Visa"].apr == pytest.approx(0.215)
    assert debts["Car"].apr == pytest.approx(0.065) and debts["Car"].remaining_term_months == 40 and debts["Visa"].id == a.id


def test_date_column_round_trip(db, alice, plan):
    cols = [Col("name", "Goal", "text"), Col("target_amount", "Target", "money"), Col("target_date", "Date", "date"),
            Col("priority", "Priority", "int")]
    pr.add_item(db, alice.id, plan.id, "goal", name="Trip", target_amount=3000, target_date=datetime.date(2028, 5, 1), priority=2)
    frame = to_frame(pr.list_items(db, alice.id, plan.id, "goal"), cols)
    assert str(frame.loc[0, "target_date"].date()) == "2028-05-01"
    assert sync_items(db, alice.id, plan.id, "goal", from_frame(frame, cols)).changed is False     # untouched = no write
    frame.loc[len(frame)] = {"id": float("nan"), "name": "Car", "target_amount": 9000.0, "target_date": pd.NaT, "priority": 3.0,
                             "_remove": False}
    assert sync_items(db, alice.id, plan.id, "goal", from_frame(frame, cols)).added == 1


def test_stored_values_missing_from_the_dropdown_list_are_kept_visible(db, alice, plan):
    """A value saved before the lists existed (e.g. 'retirement') must still display, never silently vanish."""
    from frontend.tables import _options_for
    pr.add_item(db, alice.id, plan.id, "pre_tax_contribution", name="Old", monthly_amount=5, category="retirement")
    col = Col("category", "Category", "select", (("401k", "401(k)"), ("hsa", "HSA")))
    opts = _options_for(col, pr.list_items(db, alice.id, plan.id, "pre_tax_contribution"))
    assert opts == {"401k": "401(k)", "hsa": "HSA", "retirement": "Retirement"}


def test_ticking_remove_deletes_the_row_on_save(db, alice, plan):
    pr.add_item(db, alice.id, plan.id, "debt", name="Keep", debt_type="other", balance=1, apr=0, minimum_payment=0)
    pr.add_item(db, alice.id, plan.id, "debt", name="Drop", debt_type="other", balance=1, apr=0, minimum_payment=0)
    frame = to_frame(pr.list_items(db, alice.id, plan.id, "debt"), DEBT_COLS)
    frame.loc[frame["name"] == "Drop", "_remove"] = True
    result = sync_items(db, alice.id, plan.id, "debt", from_frame(frame, DEBT_COLS))
    assert (result.deleted, result.updated, result.added) == (1, 0, 0)
    assert [d.name for d in pr.list_items(db, alice.id, plan.id, "debt")] == ["Keep"]
