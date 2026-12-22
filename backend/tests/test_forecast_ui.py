"""The Forecast page, headless. Needs the one-line page registration in streamlit_app.py (see STEP12 notes)."""
from pathlib import Path

import pytest

from backend.app.configuration import database
from backend.app.scripts.seed import seed_demo
from backend.app.services import llm_client
from backend.tests.test_ui import DEMO, app_db, claims, open_app, pick, texts  # noqa: F401  (app_db is a fixture)

PAGE = "frontend/views/forecast.py"
pytestmark = pytest.mark.skipif('"forecast"' not in (Path(__file__).resolve().parents[2] / "streamlit_app.py").read_text(),
                                reason="register the Forecast page in streamlit_app.py first (see STEP12 notes)")


def _open(who=DEMO):
    at = open_app(who=who)
    at.switch_page(PAGE).run()
    assert not at.exception, [e.message for e in at.exception]
    return at


@pytest.fixture
def demo(app_db):
    with database.session_scope() as db:
        seed_demo(db)


def test_page_shows_the_forecast_for_the_demo_plan(demo):
    at = _open()
    page = texts(at)
    assert at.title[0].value == "Forecast"
    assert "a model, not a prediction" in page.lower()
    assert "Chance of reaching your target" in page and "Typical net worth at" in page and "Chance money lasts to 95" in page
    assert "Net worth at a chosen age" in [h.value for h in at.subheader]
    assert at.toggle[0].value is True and at.slider


def test_changing_the_age_updates_the_readout(demo):
    at = _open()
    target = int(at.slider[0].min) + 5
    at.slider[0].set_value(target).run()
    assert not at.exception
    assert f"At age {target}," in texts(at)


def test_switching_to_future_dollars_changes_the_numbers(demo):
    at = _open()
    real = texts(at)
    at.toggle[0].set_value(False).run()
    assert not at.exception and texts(at) != real


def test_saving_and_resetting_settings(demo):
    at = _open()
    pick(at.number_input, "Retirement age").set_value(60)
    pick(at.number_input, "Stock return (%)").set_value(5.0)
    pick(at.button, "Save and re-run").click().run()
    assert not at.exception, [e.message for e in at.exception]
    page = texts(at)
    assert "Forecast settings saved." in page and "retirement age" in page and "stock return" in page
    assert "Typical net worth at 60" in page
    pick(at.button, "Back to defaults").click().run()
    page = texts(at)
    assert "Forecast settings reset." in page and "You are using your own value" not in page


def test_bad_values_are_refused_politely(demo):
    at = _open()
    pick(at.number_input, "Retirement age").set_value(99)           # after the forecast end age (95)
    pick(at.button, "Save and re-run").click().run()
    assert not at.exception
    assert [e.value for e in at.error] and "after the forecast end age" in at.error[0].value


def test_a_plan_without_an_age_explains_what_to_add(app_db):
    at = open_app(who=claims(7))
    at.switch_page(PAGE).run()
    assert not at.exception, [e.message for e in at.exception]
    assert any("age" in i.value.lower() for i in at.info)


def test_the_assistant_reads_the_forecast_numbers(demo, monkeypatch):
    monkeypatch.setenv("AGENT_ENABLED", "true")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    sent = []
    monkeypatch.setattr(llm_client, "chat", lambda messages, *, model, api_key, **kw:
                        (sent.append(messages), llm_client.LLMReply("It is a range.", model, 10))[1])
    at = _open()
    pick(at.button, "💬").click().run()
    pick(at.button, "I agree, continue").click().run()
    at.chat_input[0].set_value("How do I read this chart?").run()
    assert not at.exception, [e.message for e in at.exception]
    assert "Forecast of 5,000 simulated futures" in str(sent[0]) and "FORECAST plays out" in str(sent[0])
