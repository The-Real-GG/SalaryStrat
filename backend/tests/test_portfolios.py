import pytest
from sqlalchemy.exc import IntegrityError

from backend.app.models import Debt
from backend.app.repositories import analysis_repository as analysis
from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories import roth_ira_repository as iras
from backend.app.repositories.errors import NotFoundError, ValidationError


# ----------------------------------------------------------------------- basic CRUD
def test_create_portfolio_has_defaults_and_empty_income_expenses(db, alice):
    p = pr.create_portfolio(db, alice.id)
    assert p.name == "My Plan" and p.risk_tolerance == "moderate" and p.target_retirement_age == 67
    assert p.income.gross_monthly_income == 0 and p.expenses.housing == 0


def test_get_or_create_default_is_idempotent(db, alice):
    a = pr.get_or_create_default_portfolio(db, alice.id)
    b = pr.get_or_create_default_portfolio(db, alice.id)
    assert a.id == b.id


def test_update_and_upsert(db, alice):
    p = pr.create_portfolio(db, alice.id)
    pr.update_portfolio(db, alice.id, p.id, risk_tolerance="Aggressive", dependents=2)
    assert pr.get_portfolio(db, alice.id, p.id).risk_tolerance == "aggressive"
    pr.upsert_income(db, alice.id, p.id, gross_monthly_income=8000, net_monthly_income=6000)
    pr.upsert_income(db, alice.id, p.id, other_monthly_income=100)       # partial update keeps earlier values
    inc = pr.load_full_portfolio(db, alice.id, p.id).income
    assert (inc.gross_monthly_income, inc.net_monthly_income, inc.other_monthly_income) == (8000, 6000, 100)
    pr.upsert_expenses(db, alice.id, p.id, housing=1500.555)
    assert pr.load_full_portfolio(db, alice.id, p.id).expenses.housing == 1500.56   # rounded to cents


def test_items_crud_and_holdings(db, alice):
    p = pr.create_portfolio(db, alice.id)
    acct = pr.add_item(db, alice.id, p.id, "investment_account", name="401k", account_type="401k",
                       balance=1000, allocation={"stocks": 0.6, "bonds": 0.4})
    assert acct.account_type == "401K"                                  # normalised
    h = pr.add_holding(db, alice.id, acct.id, name="Index", value=600, category="equities")
    assert h.category == "EQUITIES"
    pr.update_holding(db, alice.id, h.id, value=650)
    assert pr.list_holdings(db, alice.id, acct.id)[0].value == 650
    pr.update_item(db, alice.id, "investment_account", acct.id, balance=1200)
    full = pr.load_full_portfolio(db, alice.id, p.id)
    assert full.investment_accounts[0].balance == 1200 and len(full.investment_accounts[0].holdings) == 1
    pr.delete_holding(db, alice.id, h.id)
    pr.delete_item(db, alice.id, "investment_account", acct.id)
    assert pr.list_items(db, alice.id, p.id, "investment_account") == []


def test_goal_dates_accept_iso_strings(db, alice):
    p = pr.create_portfolio(db, alice.id)
    g = pr.add_item(db, alice.id, p.id, "goal", name="Trip", target_amount=3000, target_date="2028-05-01")
    assert str(g.target_date) == "2028-05-01"
    with pytest.raises(ValidationError):
        pr.add_item(db, alice.id, p.id, "goal", name="Bad", target_amount=1, target_date="soon")


def test_delete_portfolio_cascades(db, alice):
    p = pr.create_portfolio(db, alice.id)
    pr.add_item(db, alice.id, p.id, "debt", name="Loan", debt_type="personal_loan", balance=5, apr=0.1,
                minimum_payment=1)
    pr.upsert_income(db, alice.id, p.id, gross_monthly_income=1)
    pr.delete_portfolio(db, alice.id, p.id)
    db.expire_all()
    assert db.query(Debt).count() == 0
    with pytest.raises(NotFoundError):
        pr.get_portfolio(db, alice.id, p.id)


# ------------------------------------------------------------------ validation
@pytest.mark.parametrize("kind,fields", [
    ("debt", dict(name="X", debt_type="credit_card", balance=-5, apr=0.1, minimum_payment=1)),   # negative
    ("debt", dict(name="X", debt_type="crypto_loan", balance=5, apr=0.1, minimum_payment=1)),    # bad enum
    ("debt", dict(name="  ", debt_type="other", balance=5, apr=0.1, minimum_payment=1)),         # blank name
    ("debt", dict(name="X", debt_type="other", balance="lots", apr=0.1, minimum_payment=1)),     # not a number
    ("debt", dict(name="X", debt_type="other", balance=float("nan"), apr=0.1, minimum_payment=1)),
    ("debt", dict(name="X", debt_type="other", balance=10 ** 13, apr=0.1, minimum_payment=1)),   # too large
    ("debt", dict(name="X", debt_type="other", balance=True, apr=0.1, minimum_payment=1)),       # bool is not a number
    ("debt", dict(name="X", debt_type="other", balance=5, apr=0.1, minimum_payment=1, evil=1)),  # unknown field
    ("debt", dict(name="X", debt_type="other", balance=5, apr=0.1, minimum_payment=1, portfolio_id=99)),
    ("debt", dict(debt_type="other", balance=5, apr=0.1, minimum_payment=1)),                    # missing name
    ("goal", dict(name="G", target_amount=1, priority=9)),                                       # DB range check
    ("investment_account", dict(name="A", account_type="401K", balance=1, allocation={"a": 0.5})),  # not 100%
    ("investment_account", dict(name="A", account_type="CRYPTO", balance=1)),
    ("nonsense_kind", dict(name="x")),
])
def test_invalid_items_rejected(db, alice, kind, fields):
    p = pr.create_portfolio(db, alice.id)
    with pytest.raises(ValidationError):
        pr.add_item(db, alice.id, p.id, kind, **fields)


def test_database_enforces_enum_checks_too(db, alice):
    from backend.app.models import Goal
    p = pr.create_portfolio(db, alice.id)
    db.add(Goal(portfolio_id=p.id, name="G", target_amount=1, current_amount=0, priority=9))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_database_check_constraints_back_up_the_repo(db, alice):
    p = pr.create_portfolio(db, alice.id)
    db.add(Debt(portfolio_id=p.id, name="Sneaky", debt_type="other", balance=-1, apr=0, minimum_payment=0))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_portfolio_limits(db, alice):
    for _ in range(pr.MAX_PORTFOLIOS_PER_USER):
        pr.create_portfolio(db, alice.id)
    with pytest.raises(ValidationError):
        pr.create_portfolio(db, alice.id)


# --------------------------------------------------- ISOLATION BETWEEN USERS (security)
def test_user_cannot_touch_another_users_data(db, alice, bob):
    p = pr.create_portfolio(db, alice.id, name="Alice plan")
    debt = pr.add_item(db, alice.id, p.id, "debt", name="Visa", debt_type="credit_card", balance=100,
                       apr=0.2, minimum_payment=5)
    acct = pr.add_item(db, alice.id, p.id, "investment_account", name="401k", account_type="401K", balance=5)
    holding = pr.add_holding(db, alice.id, acct.id, name="Idx", value=1)
    snap = analysis.add_snapshot(db, alice.id, p.id, composite_score=70, grade="B")
    ira = iras.create_ira(db, alice.id, owner_birthdate="1990-01-01", open_date="2015-01-01")

    attempts = [
        lambda: pr.get_portfolio(db, bob.id, p.id),
        lambda: pr.update_portfolio(db, bob.id, p.id, name="pwned"),
        lambda: pr.delete_portfolio(db, bob.id, p.id),
        lambda: pr.load_full_portfolio(db, bob.id, p.id),
        lambda: pr.upsert_income(db, bob.id, p.id, gross_monthly_income=1),
        lambda: pr.upsert_expenses(db, bob.id, p.id, housing=1),
        lambda: pr.list_items(db, bob.id, p.id, "debt"),
        lambda: pr.add_item(db, bob.id, p.id, "debt", name="x", debt_type="other", balance=1, apr=0,
                            minimum_payment=0),
        lambda: pr.get_item(db, bob.id, "debt", debt.id),
        lambda: pr.update_item(db, bob.id, "debt", debt.id, balance=0),
        lambda: pr.delete_item(db, bob.id, "debt", debt.id),
        lambda: pr.list_holdings(db, bob.id, acct.id),
        lambda: pr.add_holding(db, bob.id, acct.id, name="x", value=1),
        lambda: pr.update_holding(db, bob.id, holding.id, value=0),
        lambda: pr.delete_holding(db, bob.id, holding.id),
        lambda: analysis.list_snapshots(db, bob.id, p.id),
        lambda: analysis.add_snapshot(db, bob.id, p.id),
        lambda: iras.get_ira(db, bob.id, ira.id),
        lambda: iras.update_ira(db, bob.id, ira.id, earnings_balance=1),
        lambda: iras.delete_ira(db, bob.id, ira.id),
    ]
    for attempt in attempts:
        with pytest.raises(NotFoundError):
            attempt()

    assert pr.get_portfolio(db, alice.id, p.id).name == "Alice plan"      # untouched
    assert pr.list_portfolios(db, bob.id) == [] and iras.list_iras(db, bob.id) == []
    assert snap.id and analysis.latest_snapshot(db, alice.id, p.id).id == snap.id


# --------------------------------------------------------------- snapshots & IRA
def test_snapshots_ordering_and_pruning(db, alice, monkeypatch):
    p = pr.create_portfolio(db, alice.id)
    monkeypatch.setattr(analysis, "KEEP_PER_PORTFOLIO", 3)
    for score in range(5):
        analysis.add_snapshot(db, alice.id, p.id, composite_score=score, result_json={"s": score},
                              recommendations_json=[{"title": "t"}])
    snaps = analysis.list_snapshots(db, alice.id, p.id, limit=10)
    assert [s.composite_score for s in snaps] == [4, 3, 2]
    assert snaps[0].result_json == {"s": 4} and snaps[0].recommendations_json == [{"title": "t"}]


def test_ira_validation(db, alice):
    ok = iras.create_ira(db, alice.id, ira_type="Roth", owner_birthdate="1990-05-05", open_date="2014-01-01")
    assert ok.ira_type == "roth"
    for bad in [dict(owner_birthdate="2999-01-01", open_date="2999-01-02"),
                dict(owner_birthdate="1990-01-01", open_date="1980-01-01"),
                dict(owner_birthdate="1990-01-01", open_date="2999-01-01"),
                dict(owner_birthdate="1990-01-01", open_date="2000-01-01", ira_type="sep"),
                dict(open_date="2000-01-01")]:
        with pytest.raises(ValidationError):
            iras.create_ira(db, alice.id, **bad)
