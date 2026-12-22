"""Pre-launch checker, legal text, logging redaction and settings (Step 15)."""
import logging

from sqlalchemy import create_engine, text

from backend.app.configuration import logging_setup
from backend.tests.test_ui import app_db  # noqa: F401
from backend.app.scripts import preflight as P

GOOD_AUTH = {"redirect_uri": "https://salarystrat.streamlit.app/oauth2callback", "cookie_secret": "x9Qe3mZ7pLk2Vb8NcT4yHa6RwUj1DsFg",
             "client_id": "1234-abc.apps.googleusercontent.com", "client_secret": "GOCSPX-realsecretvalue",
             "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration"}
GOOD = dict(app_env="production", database_url="postgresql+psycopg://postgres.abcd:pw123@aws-0-us-east-1.pooler.supabase.com:5432/postgres",
            dev_login_raw="", auth=GOOD_AUTH, legal_name="Alex Doe", support_email="alex@mail.com", app_url="https://salarystrat.streamlit.app",
            agent_enabled="", groq_key="")


def levels(**over):
    return [lv for lv, _ in P.check_settings(**{**GOOD, **over})]


def msgs(**over):
    return " ".join(m for _, m in P.check_settings(**{**GOOD, **over}))


def test_a_correct_production_setup_has_no_failures_or_warnings():
    assert set(levels()) == {"PASS"}


def test_each_dangerous_setting_fails():
    assert "FAIL" in levels(app_env="development")
    assert "FAIL" in levels(dev_login_raw="true")
    assert "FAIL" in levels(database_url="sqlite:///x.db")
    assert "DIRECT" in msgs(database_url="postgresql://postgres:pw@db.abcd.supabase.co:5432/postgres")
    assert "FAIL" in levels(database_url="postgresql://u:[YOUR-PASSWORD]@x.pooler.supabase.com:5432/postgres")
    assert "FAIL" in levels(auth={**GOOD_AUTH, "redirect_uri": "http://localhost:8501/oauth2callback"})
    assert "FAIL" in levels(auth={**GOOD_AUTH, "cookie_secret": "short"})
    assert "FAIL" in levels(auth={**GOOD_AUTH, "client_secret": "replace-with-google-client-secret"})
    assert "FAIL" in levels(auth={})
    assert "FAIL" in levels(agent_enabled="true", groq_key="")


def test_missing_legal_details_only_warn():
    assert "WARN" in levels(legal_name="", support_email="")
    assert "FAIL" not in levels(legal_name="", support_email="")


def test_secrets_never_appear_in_messages():
    text_out = msgs(dev_login_raw="true", auth={**GOOD_AUTH, "cookie_secret": "short"})
    assert "pw123" not in text_out and "GOCSPX" not in text_out and "short" not in text_out.replace("is short", "")


def test_database_check_reports_migrations_and_handles_errors(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path}/t.db")
    with eng.begin() as c:
        c.execute(text("create table alembic_version (version_num text)"))
        c.execute(text("insert into alembic_version values ('0011')"))
    ok = P.check_database(eng, "0011")
    assert ok[0] == ("PASS", "Database connection works.") and ok[1][0] == "PASS"
    assert any(lv == "FAIL" and "0011" in m for lv, m in P.check_database(eng, "0012"))
    bad = create_engine("sqlite:////nonexistent_dir/x.db")
    assert P.check_database(bad, "0011")[-1][0] == "FAIL"


def test_head_revision_matches_the_latest_migration():
    assert P._head_revision() == "0011"


def test_log_filter_hides_database_passwords():
    rec = logging.LogRecord("x", logging.INFO, "", 0, "connecting to postgresql+psycopg://user:supersecret@host:5432/db now", (), None)
    logging_setup._Redact().filter(rec)
    assert "supersecret" not in rec.getMessage() and "***@" in rec.getMessage()


def test_legal_text_names_the_real_data_flows():
    from frontend import legal
    on, off = legal.privacy_md(True), legal.privacy_md(False)
    assert "Groq" in on and "switched off" in off
    for word in ("Supabase", "Streamlit", "Google", "delete", "18"):
        assert word in off
    assert "not financial" in legal.not_advice_md().lower()
    assert "as is" in legal.terms_md()


def test_signed_out_page_shows_the_legal_sections():
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parents[2] / "streamlit_app.py"), default_timeout=30).run()
    labels = [e.label for e in at.expander]
    assert {"Not financial advice", "Privacy notice", "Terms of use"} <= set(labels)


def test_account_page_has_the_legal_section(app_db):
    from backend.tests.test_ui import DEMO, open_app
    at = open_app(who=DEMO)
    at.switch_page("frontend/views/account.py").run()
    assert not at.exception
    assert {"Privacy notice", "Terms of use"} <= {e.label for e in at.expander}


def test_secrets_file_flag_loads_values_without_leaking(tmp_path, monkeypatch, capsys):
    f = tmp_path / "prod.toml"
    f.write_text('APP_ENV = "production"\nLEGAL_NAME = "Alex"\n[auth]\nclient_id = "abc"\n')
    for k in ("LEGAL_NAME", "APP_ENV"):
        monkeypatch.setenv(k, "placeholder")      # so monkeypatch restores/removes them when the test ends
        monkeypatch.delenv(k)
    auth = P._load_secrets_file(str(f))
    import os
    assert auth == {"client_id": "abc"} and os.environ["LEGAL_NAME"] == "Alex"
