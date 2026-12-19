"""
End-to-end tests of the real Streamlit app, driven headlessly with Streamlit's AppTest.
Each test gets its own in-memory database and pretends Google isn't configured unless it says otherwise, so the
results never depend on your real .streamlit/secrets.toml. (st.data_editor tables can't be clicked by AppTest, so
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
from frontend import auth

APP = str(pathlib.Path(__file__).resolve().parents[2] / "streamlit_app.py")
PAGES = {name: f"frontend/views/{name}.py" for name in ("home", "dashboard", "portfolio", "roth_ira", "account")}
TAGLINE = "Every dollar in its perfect place."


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
    monkeypatch.setattr(auth, "auth_problems", lambda *a, **k: ["(test) Google sign-in is not configured."])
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
                      + [w.value for w in at.warning] + [i.value for i in at.info] + [t.value for t in at.text]
                      + [c.value for c in at.caption])


def on_landing(at):
    return TAGLINE in texts(at)


# ---------------------------------------------------------------------------- signed-out
def test_signed_out_visitor_sees_only_the_landing_page(app_db):
    at = open_app()
    assert on_landing(at) and [b.label for b in at.button] == ["Continue as demo user"]            # dev mode only
    assert not at.selectbox and not at.page_link


def test_google_button_appears_once_auth_is_configured(app_db, monkeypatch):
    monkeypatch.setattr(auth, "auth_problems", lambda *a, **k: [])
    at = open_app()
    assert [b.label for b in at.button] == ["Sign in with Google", "Continue as demo user"]


def test_setup_help_says_exactly_what_is_wrong(app_db, monkeypatch):
    monkeypatch.setattr(config, "DEV_LOGIN", False)
    monkeypatch.setattr(auth, "auth_problems", lambda *a, **k: ["[auth] is missing `client_id`."])
    at = open_app()
    assert not at.button and any("isn't configured" in w.value and "missing `client_id`" in w.value for w in at.warning)


def test_dev_login_cannot_be_used_when_switched_off(app_db, monkeypatch):
    monkeypatch.setattr(config, "DEV_LOGIN", False)             # e.g. APP_ENV=production
    at = open_app(who=claims(1))                                # attacker pre-seeds a fake identity
    assert on_landing(at) and not at.selectbox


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


def test_unverified_google_email_is_refused(app_db):
    at = open_app(who=claims(1, email_verified=False))
    assert on_landing(at) and any("not verified" in e.value for e in at.error)


# ------------------------------------------------------------------------ welcome page
def test_demo_button_signs_in_and_shows_the_welcome_page(app_db):
    at = open_app()
    at.button[0].click().run()
    assert "Welcome Back" in texts(at) and "Demo" in texts(at) and at.session_state["user_id"]
    assert not at.selectbox                                     # the landing pages have no side panel


def test_welcome_page_greets_by_first_name(app_db):
    at = open_app(who=claims(1, name="Sam Lee"))
    greeting = next(m.value for m in at.markdown if "Welcome Back" in m.value)
    assert ">Sam<" in greeting and "Lee" not in greeting


# --------------------------------------------------------------------------- dashboard
def test_dashboard_title_and_side_panel(app_db):
    at = open_app(who=claims(1, name="Sam Lee"), page="dashboard")
    assert at.title[0].value == "Sam\u2019s Dashboard"
    panel = " ".join(m.value for m in at.sidebar.markdown)
    assert "Sam<br>Lee" in panel and [p.label for p in at.sidebar.page_link] == ["Dashboard", "My Portfolio", "IRA Tracker", "Account"]
    assert pick(at.sidebar.selectbox, "Plan")


def test_new_user_is_asked_for_missing_details(app_db):
    at = open_app(who=claims(1), page="dashboard")
    assert any("Complete these details" in w.value for w in at.warning)
    assert "Enter your age" in texts(at) and "Enter your gross monthly income" in texts(at)
    with database.session_scope() as db:
        assert db.query(User).filter_by(email="ui1@example.com").count() == 1
        assert len(pr.list_portfolios(db, db.query(User).one().id)) == 1       # a default plan was created


def test_seeded_user_sees_score_plan_and_numbers(app_db):
    with database.session_scope() as db:
        seed_demo(db)
    at = open_app(who=DEMO, page="dashboard")
    page = texts(at)
    assert at.title[0].value == "Demo\u2019s Dashboard"
    for expected in ("$142,600", "$960", "$373,300", "$230,700", "59.7/100", "Biggest Risk:", "Emergency Reserve"):
        assert expected in page, expected
    assert page.count("ss-bar-fill") >= 6                                       # one orange-on-teal bar per score + the total
    expanders = " | ".join(e.label for e in at.expander)
    assert "Capture Your Full Employer Match" in expanders and "Accelerate High-Interest Debt Payoff" in expanders


def test_rerun_analysis_button_adds_a_history_point(app_db):
    with database.session_scope() as db:
        uid, pid = seed_demo(db)
    at = open_app(who=DEMO, page="dashboard")
    press(at, "Re-run analysis \u27f3")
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

    pick(at.text_input, "Your pay").set_value("6000 a month")
    pick(at.number_input, "Your take-home per month (0 = estimate it for me)").set_value(4500)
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
    page = texts(at)
    assert "/100" in page and "$2,800" in page                                  # 4,500 - 1,700
    assert at.session_state["user_name"] == "Sam Lee" and at.title[0].value == "Sam\u2019s Dashboard"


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


def test_profile_dropdowns_show_friendly_labels(app_db):
    at = open_app(who=claims(1), page="portfolio")
    assert "Self-employed" in pick(at.selectbox, "Employment status").options
    assert "Moderate" in pick(at.selectbox, "Investing style").options


# ------------------------------------------------------------------- the add-a-row forms
def _plan_id():
    with database.session_scope() as db:
        return pr.list_portfolios(db, db.query(User).one().id)[0].id


def test_add_form_adds_a_cash_account_using_dropdown_values(app_db):
    at = open_app(who=claims(1), page="portfolio")
    key = f"add_cash_account_{_plan_id()}_0"
    kinds = at.selectbox(key=f"{key}_account_type")
    assert "High-yield savings" in kinds.options and "Money market" in kinds.options and len(kinds.options) >= 8
    purposes = at.selectbox(key=f"{key}_purpose")
    assert "Emergency fund" in purposes.options and len(purposes.options) >= 10        # a substantial list, not free text
    at.text_input(key=f"{key}_name").set_value("Rainy day")
    kinds.set_value("money_market")                       # AppTest sets the stored value; a browser sends the position
    purposes.set_value("emergency")
    at.number_input(key=f"{key}_balance").set_value(2500)
    at.number_input(key=f"{key}_interest_rate").set_value(4.25)                         # typed as a percent
    press(at, "Add")
    assert "Saved: 1 added." in texts(at)
    with database.session_scope() as db:
        row = pr.list_items(db, db.query(User).one().id, _plan_id(), "cash_account")[0]
        assert (row.name, row.account_type, row.purpose, row.balance) == ("Rainy day", "money_market", "emergency", 2500)
        assert row.interest_rate == pytest.approx(0.0425)                                # stored as a fraction


def test_add_form_reports_missing_fields_instead_of_saving(app_db):
    at = open_app(who=claims(1), page="portfolio")
    press(at, "Add")                                                                    # name left blank
    assert any("name" in e.value.lower() for e in at.error)
    with database.session_scope() as db:
        assert pr.list_items(db, db.query(User).one().id, _plan_id(), "cash_account") == []


# ------------------------------------------------------------------------------- plans
def test_creating_a_second_plan_and_switching(app_db):
    at = open_app(who=claims(1), page="portfolio")
    pick(at.text_input, "New plan name").set_value("After raise")
    press(at, "Create new plan")
    at.run()
    selector = pick(at.sidebar.selectbox, "Plan")
    assert list(selector.options) == ["My Plan", "After raise"]
    with database.session_scope() as db:
        newest = pr.list_portfolios(db, db.query(User).one().id)[-1]
    assert newest.name == "After raise" and selector.value == newest.id and at.session_state["portfolio_id"] == newest.id


# --------------------------------------------------------------------------------- isolation
def test_users_never_see_each_others_data(app_db):
    with database.session_scope() as db:
        seed_demo(db)
    demo = open_app(who=DEMO, page="dashboard")
    other = open_app(who=claims(7), page="dashboard")
    assert "$142,600" in texts(demo) and "$142,600" not in texts(other)
    assert demo.session_state["user_id"] != other.session_state["user_id"]
    assert pick(other.sidebar.selectbox, "Plan").options != pick(demo.sidebar.selectbox, "Plan").options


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
    assert "ui1@example.com" in texts(at) and at.get("download_button")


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
    assert on_landing(at)


def test_sign_out_returns_to_the_landing_page(app_db):
    at = open_app(who=claims(1), page="account")
    press(at, "Sign out")
    assert on_landing(at) and not at.selectbox


# ------------------------------------------------------------- dashboard polish and resilience
def test_dashboard_history_chart_comes_with_a_time_slider(app_db):
    with database.session_scope() as db:
        seed_demo(db)
    at = open_app(who=DEMO, page="dashboard")
    assert not at.select_slider                                 # a single analysis: no chart yet
    press(at, "Re-run analysis \u27f3")
    assert [s.label for s in at.select_slider] == ["Time range"]
    assert any("Score over time" in s.value for s in at.subheader)


def test_an_excellent_score_displays_on_the_dashboard(app_db):
    from backend.tests.test_grade_and_resilience import make_excellent
    with database.session_scope() as db:
        make_excellent(db)
    at = open_app(who=DEMO, page="dashboard")
    assert "Excellent" in texts(at) and "/100" in texts(at)


def test_dashboard_shows_a_friendly_message_if_loading_fails(app_db, monkeypatch):
    from backend.app.services import analysis_service as svc
    with database.session_scope() as db:
        seed_demo(db)

    def boom(*args, **kwargs):
        raise RuntimeError("simulated database outage")
    monkeypatch.setattr(svc, "get_overview", boom)
    at = open_app(who=DEMO, page="dashboard")                    # open_app fails the test on any raw exception
    assert any("couldn't load your dashboard" in e.value for e in at.error)


def test_dashboard_says_so_when_a_score_could_not_be_saved(app_db, monkeypatch):
    from sqlalchemy.exc import DataError
    from backend.app.repositories import analysis_repository as snaps
    with database.session_scope() as db:
        seed_demo(db)

    def boom(*args, **kwargs):
        raise DataError("INSERT", {}, Exception("value too long"))
    monkeypatch.setattr(snaps, "add_snapshot", boom)
    at = open_app(who=DEMO, page="dashboard")
    assert any("couldn't add it to your score history" in c.value for c in at.caption) and "/100" in texts(at)

# ------------------------------------------------------------- single and dual incomes (Step 6)
def _plan_for(email):
    with database.session_scope() as db:
        user = db.query(User).filter_by(email=email).one()
        return pr.load_full_portfolio(db, user.id, pr.list_portfolios(db, user.id)[0].id)


def test_pay_can_be_typed_any_way_and_is_understood(app_db):
    at = open_app(who=claims(1), page="portfolio")
    pick(at.text_input, "Your pay").set_value("$42.50/hr")
    pick(at.number_input, "Housing (rent, or property tax / HOA / maintenance)").set_value(1200)
    press(at, "Save income & expenses")
    assert "Saved." in texts(at)
    plan = _plan_for("ui1@example.com")
    assert plan.earners[0].pay_basis == "hour" and plan.earners[0].pay_amount == 42.5
    assert plan.income.gross_monthly_income == pytest.approx(42.5 * 2080 / 12, abs=0.01)
    assert plan.income.household_type == "single"
    page = texts(at)
    assert "What we understood" in page and "(est.)" in page            # take-home was left at 0, so it was estimated
    assert pick(at.text_input, "Your pay").value == "$42.50 per hour"      # shown back in a form it can read again


def test_a_pay_the_app_cannot_read_gets_a_friendly_error_and_saves_nothing(app_db):
    at = open_app(who=claims(1), page="portfolio")
    pick(at.text_input, "Your pay").set_value("85-95k")
    press(at, "Save income & expenses")
    assert "single amount" in texts(at) or "range" in texts(at)
    assert _plan_for("ui1@example.com").earners == []


def test_two_incomes_can_be_entered_and_combined(app_db):
    at = open_app(who=claims(1), page="portfolio")
    assert "Partner's pay" not in [w.label for w in at.text_input]
    pick(at.radio, "Who earns income in this plan?").set_value("dual").run()
    assert not at.exception
    pick(at.text_input, "Your pay").set_value("85k")
    pick(at.number_input, "Your take-home per month (0 = estimate it for me)").set_value(5200)
    pick(at.text_input, "Partner's name (optional)").set_value("Jordan")
    pick(at.text_input, "Partner's pay").set_value("3,000 biweekly")
    pick(at.number_input, "Partner's take-home per month (0 = estimate it for me)").set_value(5000)
    pick(at.number_input, "Housing (rent, or property tax / HOA / maintenance)").set_value(1800)
    press(at, "Save income & expenses")
    assert "Saved." in texts(at)
    plan = _plan_for("ui1@example.com")
    assert [e.position for e in plan.earners] == [1, 2] and plan.earners[1].label == "Jordan"
    assert plan.income.household_type == "dual" and plan.income.net_monthly_income == 10200
    assert plan.income.gross_monthly_income == pytest.approx((85000 + 78000) / 12, abs=0.01)
    page = texts(at)
    assert "Household" in page and "Jordan" in page and "of the household's gross income" in page
    assert pick(at.radio, "Who earns income in this plan?").value == "dual"      # still two incomes after the save


def test_going_back_to_one_income_forgets_the_partner(app_db):
    at = open_app(who=claims(1), page="portfolio")
    pick(at.radio, "Who earns income in this plan?").set_value("dual").run()
    pick(at.text_input, "Your pay").set_value("85k")
    pick(at.text_input, "Partner's pay").set_value("60k")
    press(at, "Save income & expenses")
    assert len(_plan_for("ui1@example.com").earners) == 2
    pick(at.radio, "Who earns income in this plan?").set_value("single").run()
    assert "Partner's pay" not in [w.label for w in at.text_input]
    press(at, "Save income & expenses")
    plan = _plan_for("ui1@example.com")
    assert len(plan.earners) == 1 and plan.income.household_type == "single"
    assert plan.income.gross_monthly_income == pytest.approx(85000 / 12, abs=0.01)


def test_dual_income_needs_both_pays(app_db):
    at = open_app(who=claims(1), page="portfolio")
    pick(at.radio, "Who earns income in this plan?").set_value("dual").run()
    pick(at.text_input, "Your pay").set_value("85k")
    press(at, "Save income & expenses")
    assert "Partner: enter a pay amount" in texts(at)
    assert _plan_for("ui1@example.com").earners == []


def test_the_demo_profile_shows_its_income_on_the_page(app_db):
    with database.session_scope() as db:
        seed_demo(db)
    at = open_app(who=DEMO, page="portfolio")
    assert pick(at.text_input, "Your pay").value == "$7,500 per month"
    assert pick(at.number_input, "Your take-home per month (0 = estimate it for me)").value == 5600
    assert "$95,000" in [m.value for m in at.metric]                              # 7,500 x 12 + 5,000 bonus
