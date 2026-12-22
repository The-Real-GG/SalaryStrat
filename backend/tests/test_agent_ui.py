"""The AI assistant panel, with a fake model (no network)."""
import pytest

from backend.app.configuration import database
from backend.app.scripts.seed import seed_demo
from backend.app.services import llm_client
from backend.tests.test_ui import DEMO, app_db, claims, open_app, pick, texts  # noqa: F401  (app_db is a fixture)


@pytest.fixture
def agent_on(monkeypatch):
    monkeypatch.setenv("AGENT_ENABLED", "true")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    sent = []

    def fake(messages, *, model, api_key, **kw):
        sent.append({"messages": messages, "model": model, "key": api_key})
        return llm_client.LLMReply("Kelly sizes your stock share. Yours is 78%.", model, 400)
    monkeypatch.setattr(llm_client, "chat", fake)
    return sent


def _open_panel(at):
    pick(at.button, "💬").click().run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def test_nothing_appears_when_the_assistant_is_off(app_db, monkeypatch):
    monkeypatch.delenv("AGENT_ENABLED", raising=False)
    with database.session_scope() as db:
        seed_demo(db)
    at = open_app(who=DEMO, page="dashboard")
    assert not [b for b in at.button if b.label == "💬"]


def test_nothing_appears_without_a_key(app_db, monkeypatch):
    monkeypatch.setenv("AGENT_ENABLED", "true")
    monkeypatch.setenv("GROQ_API_KEY", "")
    with database.session_scope() as db:
        seed_demo(db)
    assert not [b for b in open_app(who=DEMO, page="dashboard").button if b.label == "💬"]


def test_consent_then_question_gets_an_answer_with_the_page_numbers(app_db, agent_on):
    with database.session_scope() as db:
        seed_demo(db)
    at = _open_panel(open_app(who=DEMO, page="dashboard"))
    assert "Before we start" in texts(at) and not at.chat_input
    pick(at.button, "I agree, continue").click().run()
    assert at.chat_input and "Hi! I can explain" in texts(at)
    pick(at.button, "What does the Kelly section mean for my investments?").click().run()
    assert not at.exception, [e.message for e in at.exception]
    assert "Kelly sizes your stock share" in texts(at)
    system = agent_on[0]["messages"][0]["content"]
    assert "Kelly card:" in system and "suggested stock share 78%" in system and "Demo User" not in system
    assert agent_on[0]["messages"][-1] == {"role": "user", "content": "What does the Kelly section mean for my investments?"}
    at.chat_input[0].set_value("and what if returns are lower?").run()
    assert len(agent_on) == 2 and agent_on[1]["messages"][-1]["content"] == "and what if returns are lower?"
    assert any(m["role"] == "assistant" for m in agent_on[1]["messages"][1:-1])          # earlier turns were sent


def test_daily_limit_is_shown_and_enforced(app_db, agent_on, monkeypatch):
    monkeypatch.setenv("AGENT_DAILY_LIMIT", "1")
    with database.session_scope() as db:
        seed_demo(db)
    at = _open_panel(open_app(who=DEMO, page="dashboard"))
    pick(at.button, "I agree, continue").click().run()
    at.chat_input[0].set_value("hello there").run()
    assert len(agent_on) == 1
    at = open_app(who=DEMO, page="dashboard")                                     # the next visit
    _open_panel(at)
    assert "used today's questions" in texts(at) and not at.chat_input


def test_provider_outage_shows_a_friendly_message_and_gives_the_question_back(app_db, agent_on, monkeypatch):
    def down(messages, **kw):
        raise llm_client.LLMError("unavailable", "503")
    monkeypatch.setattr(llm_client, "chat", down)
    with database.session_scope() as db:
        seed_demo(db)
    at = _open_panel(open_app(who=DEMO, page="dashboard"))
    pick(at.button, "I agree, continue").click().run()
    at.chat_input[0].set_value("hello there").run()
    assert "busy right now" in texts(at) and not at.exception
    from backend.app.repositories import agent_repository
    with database.session_scope() as db:
        uid = db.execute(__import__("sqlalchemy").text("select id from users limit 1")).scalar()
        assert agent_repository.used_today(db, uid) == 0


def test_other_users_do_not_inherit_my_consent(app_db, agent_on):
    with database.session_scope() as db:
        seed_demo(db)
    at = _open_panel(open_app(who=DEMO, page="dashboard"))
    pick(at.button, "I agree, continue").click().run()
    other = _open_panel(open_app(who=claims(21), page="account"))
    assert "Before we start" in texts(other)


def test_panel_is_on_every_signed_in_page(app_db, agent_on):
    with database.session_scope() as db:
        seed_demo(db)
    for page in ("dashboard", "portfolio", "cascade", "roth_ira", "account"):
        at = open_app(who=DEMO, page=page)
        assert [b for b in at.button if b.label == "💬"], page


def test_every_question_and_answer_stays_in_order(app_db, monkeypatch):
    monkeypatch.setenv("AGENT_ENABLED", "true")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    counter = iter(range(1, 100))
    monkeypatch.setattr(llm_client, "chat", lambda messages, *, model, api_key, **kw:
                        llm_client.LLMReply(f"answer {next(counter)}", model, 10))
    with database.session_scope() as db:
        seed_demo(db)
    at = _open_panel(open_app(who=DEMO, page="dashboard"))
    pick(at.button, "I agree, continue").click().run()
    for i in (1, 2, 3):
        at.chat_input[0].set_value(f"question {i}").run()
        assert not at.exception, [e.message for e in at.exception]
    shown = [m.value for m in at.markdown if m.value.startswith(("question ", "answer "))]
    assert shown == ["question 1", "answer 1", "question 2", "answer 2", "question 3", "answer 3"]
