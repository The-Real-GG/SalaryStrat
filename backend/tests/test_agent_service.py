"""Assistant service: switches, consent, limits, fallbacks, refunds, prompt contents. A fake model replaces Groq."""
from contextlib import contextmanager

import pytest

from backend.app.repositories import agent_repository as usage
from backend.app.repositories.errors import ValidationError
from backend.app.scripts.seed import seed_demo
from backend.app.services import agent_service as S
from backend.app.services import llm_client as L
from backend.tests.test_scoring_service import _user


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("AGENT_ENABLED", "true")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.delenv("AGENT_DAILY_LIMIT", raising=False)
    monkeypatch.delenv("AGENT_GLOBAL_DAILY_LIMIT", raising=False)


@pytest.fixture
def scope(db):
    @contextmanager
    def s():
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
    return s


class Fake:
    def __init__(self, *plan):
        self.plan, self.calls = list(plan), []

    def __call__(self, messages, *, model, api_key, **kw):
        self.calls.append((model, messages))
        step = self.plan.pop(0) if self.plan else "ok"
        if isinstance(step, Exception):
            raise step
        return L.LLMReply("answer" if step == "ok" else step, model, 100)


def _ready(db):
    uid, pid = seed_demo(db)
    S.set_consent(db, uid, True)
    db.commit()
    return uid, pid


def test_off_by_default_and_without_key(db, scope, monkeypatch):
    uid, pid = _ready(db)
    monkeypatch.delenv("AGENT_ENABLED", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert not S.is_available()
    with pytest.raises(S.AgentUnavailable) as e:
        S.ask(uid, pid, "dashboard", [], "hi there", scope=scope, client=Fake())
    assert e.value.reason == "disabled"
    monkeypatch.setenv("AGENT_ENABLED", "true")
    with pytest.raises(S.AgentUnavailable) as e:
        S.ask(uid, pid, "dashboard", [], "hi there", scope=scope, client=Fake())
    assert e.value.reason == "no_key"


def test_consent_is_required_and_can_be_withdrawn(db, scope, on):
    uid, pid = seed_demo(db)
    db.commit()
    fake = Fake()
    with pytest.raises(S.AgentUnavailable) as e:
        S.ask(uid, pid, "dashboard", [], "hi there", scope=scope, client=fake)
    assert e.value.reason == "no_consent" and not fake.calls and usage.used_today(db, uid) == 0
    S.set_consent(db, uid, True)
    assert S.ask(uid, pid, "dashboard", [], "hi there", scope=scope, client=fake).text == "answer"
    S.set_consent(db, uid, False)
    with pytest.raises(S.AgentUnavailable):
        S.ask(uid, pid, "dashboard", [], "hi there", scope=scope, client=fake)


def test_prompt_contains_guide_numbers_history_and_rules_but_no_names(db, scope, on):
    uid, pid = _ready(db)
    db.get(__import__("backend.app.models", fromlist=["User"]).User, uid).name = "SECRETPERSON"
    db.commit()
    fake = Fake()
    hist = [{"role": "assistant", "content": "stray"}, {"role": "user", "content": "q1"}, {"role": "assistant", "content": "a1"}]
    S.ask(uid, pid, "dashboard", hist, "What does Kelly mean for me?", scope=scope, client=fake)
    model, msgs = fake.calls[0]
    system = msgs[0]["content"]
    assert model == S.DEFAULT_MODEL and msgs[0]["role"] == "system"
    assert "educational information, not personalised financial" in system and "PAGE GUIDE (dashboard)" in system
    assert "suggested stock share 78%" in system and "SECRETPERSON" not in system
    assert [m["role"] for m in msgs[1:]] == ["user", "assistant", "user"]                  # leading stray assistant turn dropped
    assert msgs[-1]["content"] == "What does Kelly mean for me?"


def test_history_is_trimmed(db, scope, on):
    uid, pid = _ready(db)
    hist = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}"} for i in range(40)]
    fake = Fake()
    S.ask(uid, pid, "dashboard", hist, "next one", scope=scope, client=fake)
    assert len(fake.calls[0][1]) == 1 + S.HISTORY_TURNS + 1 or len(fake.calls[0][1]) == S.HISTORY_TURNS + 1


@pytest.mark.parametrize("q", ["", "   ", None, 5, "x" * 601])
def test_bad_questions_are_rejected_before_anything_is_counted(db, scope, on, q):
    uid, pid = _ready(db)
    fake = Fake()
    with pytest.raises(ValidationError):
        S.ask(uid, pid, "dashboard", [], q, scope=scope, client=fake)
    assert not fake.calls and usage.used_today(db, uid) == 0


def test_personal_details_in_a_question_are_removed_before_sending(db, scope, on):
    uid, pid = _ready(db)
    fake = Fake()
    S.ask(uid, pid, "dashboard", [], "mail me at a@b.com, ssn 123-45-6789", scope=scope, client=fake)
    last = fake.calls[0][1][-1]["content"]
    assert "a@b.com" not in last and "123-45-6789" not in last


def test_unknown_page_is_rejected(db, scope, on):
    uid, pid = _ready(db)
    with pytest.raises(ValidationError):
        S.ask(uid, pid, "../etc", [], "hello there", scope=scope, client=Fake())


def test_per_user_daily_limit_and_remaining(db, scope, on, monkeypatch):
    monkeypatch.setenv("AGENT_DAILY_LIMIT", "2")
    uid, pid = _ready(db)
    fake = Fake()
    assert S.ask(uid, pid, "dashboard", [], "one one", scope=scope, client=fake).remaining == 1
    assert S.ask(uid, pid, "dashboard", [], "two two", scope=scope, client=fake).remaining == 0
    with pytest.raises(S.AgentUnavailable) as e:
        S.ask(uid, pid, "dashboard", [], "three", scope=scope, client=fake)
    assert e.value.reason == "user_limit" and len(fake.calls) == 2
    assert S.status(db, uid).remaining == 0


def test_limit_is_per_person_and_global_cap_protects_the_key(db, scope, on, monkeypatch):
    monkeypatch.setenv("AGENT_DAILY_LIMIT", "1")
    monkeypatch.setenv("AGENT_GLOBAL_DAILY_LIMIT", "2")
    uid, pid = _ready(db)
    b = _user(db, 31)
    S.set_consent(db, b.id, True)
    c = _user(db, 32)
    S.set_consent(db, c.id, True)
    db.commit()
    from backend.app.repositories import portfolio_repository as pr
    pb, pc = pr.create_portfolio(db, b.id).id, pr.create_portfolio(db, c.id).id
    fake = Fake()
    S.ask(uid, pid, "account", [], "first one", scope=scope, client=fake)
    S.ask(b.id, pb, "account", [], "second one", scope=scope, client=fake)            # their own allowance, unaffected by uid's
    with pytest.raises(S.AgentUnavailable) as e:
        S.ask(c.id, pc, "account", [], "third one", scope=scope, client=fake)
    assert e.value.reason == "global_limit"


def test_rate_limited_main_model_falls_back_to_the_small_one(db, scope, on):
    uid, pid = _ready(db)
    fake = Fake(L.LLMError("rate_limited", "429", 5), "from fallback")
    ans = S.ask(uid, pid, "dashboard", [], "hello there", scope=scope, client=fake)
    assert [c[0] for c in fake.calls] == [S.DEFAULT_MODEL, S.DEFAULT_FALLBACK] and ans.text == "from fallback"
    assert usage.used_today(db, uid) == 1


@pytest.mark.parametrize("err,reason", [(L.LLMError("rate_limited"), "busy"), (L.LLMError("unavailable"), "busy"),
                                        (L.LLMError("auth"), "failed"), (L.LLMError("bad_response"), "failed")])
def test_provider_failures_refund_the_question_and_hide_details(db, scope, on, err, reason):
    uid, pid = _ready(db)
    fake = Fake(err, err)
    with pytest.raises(S.AgentUnavailable) as e:
        S.ask(uid, pid, "dashboard", [], "hello there", scope=scope, client=fake)
    assert e.value.reason == reason and "k" != str(e.value) and "429" not in str(e.value)
    assert usage.used_today(db, uid) == 0


def test_auth_failure_does_not_try_the_fallback(db, scope, on):
    uid, pid = _ready(db)
    fake = Fake(L.LLMError("auth"))
    with pytest.raises(S.AgentUnavailable):
        S.ask(uid, pid, "dashboard", [], "hello there", scope=scope, client=fake)
    assert len(fake.calls) == 1


def test_a_failure_while_building_the_context_does_not_use_up_a_question(db, scope, on):
    uid, pid = _ready(db)
    with pytest.raises(Exception):
        S.ask(uid, pid + 999, "dashboard", [], "hello there", scope=scope, client=Fake())
    assert usage.used_today(db, uid) == 0


def test_only_counts_are_stored(db, scope, on):
    uid, pid = _ready(db)
    S.ask(uid, pid, "dashboard", [], "a private question about my money", scope=scope, client=Fake())
    from backend.app.models import AgentUsage
    row = db.get(AgentUsage, (uid, usage.today()))
    assert (row.questions, row.tokens) == (1, 100)
    assert not any(isinstance(v, str) for v in (row.__dict__.get(k) for k in row.__table__.columns.keys()))


def test_settings_have_safe_defaults(monkeypatch):
    for k in ("AGENT_ENABLED", "GROQ_API_KEY", "AGENT_MODEL", "AGENT_DAILY_LIMIT", "AGENT_GLOBAL_DAILY_LIMIT"):
        monkeypatch.delenv(k, raising=False)
    s = S.settings()
    assert (s["enabled"], s["api_key"], s["user_limit"], s["global_limit"]) == (False, "", 10, 800)
    monkeypatch.setenv("AGENT_DAILY_LIMIT", "junk")
    assert S.settings()["user_limit"] == 10
