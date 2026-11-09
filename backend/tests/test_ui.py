"""
End-to-end tests of the real Streamlit app, driven headlessly with Streamlit's AppTest.
Each test gets its own in-memory database. (st.data_editor tables can't be clicked by AppTest, so
table saving is covered by test_tables.py / test_portfolio_service.py instead.)
"""
import os
import pathlib

import pytest
import streamlit as st
from sqlalchemy import create_engine, event
from sqlalchemy.pool import StaticPool
from streamlit.testing.v1 import AppTest

import backend.app.models  # noqa: F401
from backend.app.configuration import config, database
from backend.app.models import User
from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories import roth_ira_repository as iras
from backend.app.scripts.seed import DEMO_EMAIL, DEMO_SUB, seed_demo

APP = str(pathlib.Path(__file__).resolve().parents[2] / "streamlit_app.py")
PAGES = {name: f"frontend/views/{name}.py" for name in ("dashboard", "portfolio", "roth_ira", "account")}


def claims(n=1, **over):
    return {"is_logged_in": True, "sub": f"ui-sub-{n}", "email": f"ui{n}@example.com", "email_verified": True,
            "name": f"UI User {n}", **over}


DEMO = {"is_logged_in": True, "sub": DEMO_SUB, "email": DEMO_EMAIL, "email_verified": True, "name": "Demo User"}


@pytest.fixture()
def app_db(monkeypatch):
    """Point the app's database at a fresh in-memory SQLite and turn on the dev login."""
    url = os.environ.get("TEST_DATABASE_URL")          # optional: run these tests on real PostgreSQL
    if url:
        engine = create_engine(config._normalize_database_url(url))
    else:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

        @event.listens_for(engine, "connect")
        def _fk(conn, _):
            cur = conn.cursor(); cur.execute("PRAGMA foreign_keys=ON"); cur.close()

    database.Base.metadata.drop_all(engine)
    database.Base.metadata.create_all(engine)
    original = database.SessionLocal.kw["bind"]
    database.SessionLocal.configure(bind=engine)
    monkeypatch.setattr(config, "DEV_LOGIN", True)
    st.cache_data.clear()
    yield engine
    database.SessionLocal.configure(bind=original)
    st.cache_data.clear()
    database.Base.metadata.drop_all(engine)
    engine.dispose()


def open_app(who=None, page=None):
    at = AppTest.from_file(APP, default_timeout=30)
    if who is not None:
        at.session_state["dev_claims"] = who
    at.run()
    if page:
        at.switch_page(PAGES[page]).run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def pick(widgets, label):
    matches = [w for w in widgets if w.label == label]
    assert matches, f"no widget labelled {label!r}; have {[w.label for w in widgets]}"
    return matches[0]


def press(at, label):
    pick(at.button, label).click().run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def texts(at):
    return " | ".join([m.value for m in at.markdown] + [e.value for e in at.error] + [s.value for s in at.success]
                      + [w.value for w in at.warning] + [i.value for i in at.info])


# ---------------------------------------------------------------------------- signed-out
def test_signed_out_visitor_sees_only_the_login_page(app_db):
    at = open_app()
    assert at.title[0].value.endswith("SalaryStrat")
    assert [b.label for b in at.button] == ["Continue as demo user"]            # dev mode only
    assert not at.selectbox and "Dashboard" not in [t.value for t in at.title]


def test_without_any_login_method_the_page_explains_how_to_set_it_up(app_db, monkeypatch):
    monkeypatch.setattr(config, "DEV_LOGIN", False)
    at = open_app()
    assert not at.button and any("isn't configured" in w.value for w in at.warning)


def test_dev_login_cannot_be_used_when_switched_off(app_db, monkeypatch):
    monkeypatch.setattr(config, "DEV_LOGIN", False)             # e.g. APP_ENV=production
    at = open_app(who=claims(1))                                # attacker pre-seeds a fake identity
    assert at.session_state["user_id"] is None if "user_id" in at.session_state else True
    assert at.title[0].value.endswith("SalaryStrat") and not at.selectbox


def test_dev_login_is_impossible_in_production_config(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEV_LOGIN", "true")
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost/db")
    import importlib
    cfg = importlib.reload(config)
    try:
        assert cfg.DEV_LOGIN is False
    finally:
        monkeypatch.undo()
        importlib.reload(config)


def test_button_logs_in_the_demo_user(app_db):
    at = open_app()
    at.button[0].click().run()
    assert at.title[0].value == "Dashboard" and at.session_state["user_id"]


def test_unverified_google_email_is_refused(app_db):
    at = open_app(who=claims(1, email_verified=False))
    assert at.title[0].value.endswith("SalaryStrat")
    assert any("not verified" in e.value for e in at.error)


# --------------------------------------------------------------------------- dashboard
def test_new_user_is_asked_for_missing_details(app_db):
    at = open_app(who=claims(1))
    assert at.title[0].value == "Dashboard"
    assert any("Complete these details" in w.value for w in at.warning)
    assert "Enter your age" in texts(at) and "Enter your gross monthly income" in texts(at)
    with database.session_scope() as db:
        assert db.query(User).filter_by(email="ui1@example.com").count() == 1
        assert len(pr.list_portfolios(db, db.query(User).one().id)) == 1       # a default plan was created


def test_seeded_user_sees_score_plan_and_numbers(app_db):
    with database.session_scope() as db:
        seed_demo(db)
    at = open_app(who=DEMO)
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Net worth"] == "$142,600" and metrics["Monthly surplus"] == "$960" and metrics["Score"] == "59.7 / 100"
    expanders = " | ".join(e.label for e in at.expander)
    assert "Capture Your Full Employer Match" in expanders and "Accelerate High-Interest Debt Payoff" in expanders
    assert "Build Full Emergency Reserves" in expanders
    assert "Debt Service" in texts(at) or "Emergency Reserve" in texts(at)


def test_rerun_analysis_button_adds_a_history_point(app_db):
    with database.session_scope() as db:
        uid, pid = seed_demo(db)
    at = open_app(who=DEMO)
    press(at, "Re-run analysis")
    from backend.app.repositories import analysis_repository as snaps
    with database.session_scope() as db:
        assert len(snaps.list_snapshots(db, uid, pid)) == 2


# ----------------------------------------------------- filling in a profile from scratch
def test_new_user_can_enter_data_and_get_a_score(app_db):
    at = open_app(who=claims(1), page="portfolio")

    pick(at.number_input, "Age").set_value(35)
    pick(at.text_input, "Your name").set_value("Sam Lee")
    press(at, "Save profile & plan")
    assert "Saved." in texts(at)

    pick(at.number_input, "Gross monthly income (before tax)").set_value(6000)
    pick(at.number_input, "Take-home monthly income (after tax and payroll deductions)").set_value(4500)
    pick(at.number_input, "Housing (rent, or property tax / HOA / maintenance)").set_value(1200)
    pick(at.number_input, "Food").set_value(500)
    press(at, "Save income & expenses")

    with database.session_scope() as db:
        user = db.query(User).filter_by(email="ui1@example.com").one()
        plan = pr.load_full_portfolio(db, user.id, pr.list_portfolios(db, user.id)[0].id)
        assert (user.age, user.name) == (35, "Sam Lee")
        assert plan.income.gross_monthly_income == 6000 and plan.expenses.housing == 1200 and plan.expenses.food == 500

    at.switch_page(PAGES["dashboard"]).run()
    assert not at.exception
    metrics = {m.label: m.value for m in at.metric}
    assert "Score" in metrics and metrics["Monthly surplus"] == "$2,800"           # 4,500 - 1,700
    assert at.session_state["user_name"] == "Sam Lee"


def test_emergency_target_zero_means_automatic(app_db):
    at = open_app(who=claims(1), page="portfolio")
    pick(at.number_input, "Emergency fund target (months, 0 = automatic)").set_value(4.0)
    press(at, "Save profile & plan")
    with database.session_scope() as db:
        uid = db.query(User).one().id
        assert pr.list_portfolios(db, uid)[0].target_emergency_months == 4
    pick(at.number_input, "Emergency fund target (months, 0 = automatic)").set_value(0.0)
    press(at, "Save profile & plan")
    with database.session_scope() as db:
        assert pr.list_portfolios(db, uid)[0].target_emergency_months is None


# ------------------------------------------------------------------------------- plans
def test_creating_a_second_plan_and_switching(app_db):
    at = open_app(who=claims(1), page="portfolio")
    pick(at.text_input, "New plan name").set_value("After raise")
    press(at, "Create new plan")
    at.run()
    selector = pick(at.selectbox, "Plan")
    assert list(selector.options) == ["My Plan", "After raise"]
    with database.session_scope() as db:
        newest = pr.list_portfolios(db, db.query(User).one().id)[-1]
    assert newest.name == "After raise" and selector.value == newest.id and at.session_state["portfolio_id"] == newest.id


# --------------------------------------------------------------------------------- isolation
def test_users_never_see_each_others_data(app_db):
    with database.session_scope() as db:
        seed_demo(db)
    demo = open_app(who=DEMO)
    other = open_app(who=claims(7))
    assert {m.label: m.value for m in demo.metric}["Net worth"] == "$142,600"
    assert "Net worth" in {m.label: m.value for m in other.metric} and \
        {m.label: m.value for m in other.metric}["Net worth"] == "$0"
    assert demo.session_state["user_id"] != other.session_state["user_id"]
    # the second user's plan id can't be used to read the first user's: the plan selector only lists their own
    assert pick(other.selectbox, "Plan").options != pick(demo.selectbox, "Plan").options


def test_signing_in_as_someone_else_switches_the_account(app_db):
    at = open_app(who=claims(1))
    first = at.session_state["user_id"]
    at.session_state["dev_claims"] = claims(2)
    at.run()
    assert at.session_state["user_id"] != first and at.session_state["user_email"] == "ui2@example.com"


# --------------------------------------------------------------------------------- IRAs
def test_ira_tracker_add_contribute_and_limit(app_db):
    at = open_app(who=claims(1), page="roth_ira")
    press(at, "Add IRA")
    assert any("Roth IRA #" in s.value for s in at.subheader)
    pick(at.number_input, "Record a contribution ($)").set_value(3000)
    press(at, "Record contribution")
    assert "Recorded a $3,000.00 contribution." in texts(at)

    pick(at.number_input, "Record a contribution ($)").set_value(5000)
    press(at, "Record contribution")
    assert "annual IRA limit of $7,500" in texts(at) and "$4,500.00 left this year" in texts(at)

    with database.session_scope() as db:
        uid = db.query(User).one().id
        assert iras.list_iras(db, uid)[0].ytd_contributions == 3000


def test_ira_withdrawal_simulation_changes_nothing(app_db):
    with database.session_scope() as db:
        seed_demo(db)
    at = open_app(who=DEMO, page="roth_ira")
    pick(at.number_input, "What if I withdraw ($)?").set_value(5000)
    press(at, "Simulate withdrawal")
    assert "Tax-Free & Penalty-Free" in texts(at) and "Nothing was changed" in texts(at)


# ------------------------------------------------------------------------------ account
def test_account_page_shows_identity_and_download(app_db):
    at = open_app(who=claims(1), page="account")
    assert "ui1@example.com" in texts(at)
    assert at.get("download_button")


def test_deleting_the_account_requires_typing_the_email_then_erases_everything(app_db):
    with database.session_scope() as db:
        seed_demo(db)
    at = open_app(who=DEMO, page="account")
    assert pick(at.button, "Permanently delete my account").disabled is True
    at.text_input[0].set_value("wrong@example.com").run()
    assert pick(at.button, "Permanently delete my account").disabled is True
    at.text_input[0].set_value(DEMO_EMAIL).run()
    press(at, "Permanently delete my account")
    with database.session_scope() as db:
        assert db.query(User).count() == 0                                   # user and everything under it is gone
        from backend.app.models import Debt, Portfolio, RothIRAAccount
        assert db.query(Portfolio).count() == db.query(Debt).count() == db.query(RothIRAAccount).count() == 0
    assert at.title[0].value.endswith("SalaryStrat")                          # back to the login page


def test_sign_out_returns_to_the_login_page(app_db):
    at = open_app(who=claims(1), page="account")
    press(at, "Sign out")
    assert at.title[0].value.endswith("SalaryStrat") and not at.selectbox
