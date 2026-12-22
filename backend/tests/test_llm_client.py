"""LLM client: every provider outcome maps to a kind the app can handle. No network: requests.post is replaced."""
import pytest
import requests

from backend.app.services import llm_client as L


class Resp:
    text = ""

    def __init__(self, status=200, body=None, headers=None, bad_json=False):
        self.status_code, self._body, self.headers, self._bad = status, body, headers or {}, bad_json

    def json(self):
        if self._bad:
            raise ValueError("not json")
        return self._body


def _post(monkeypatch, resp=None, exc=None):
    seen = {}

    def fake(url, headers, json, timeout):
        seen.update(url=url, headers=headers, json=json, timeout=timeout)
        if exc:
            raise exc
        return resp
    monkeypatch.setattr(requests, "post", fake)
    return seen


OK = {"model": "m1", "choices": [{"message": {"content": "  Hello  "}}], "usage": {"total_tokens": 321}}


def test_success_parses_text_model_and_tokens_and_sends_the_right_request(monkeypatch):
    seen = _post(monkeypatch, Resp(200, OK))
    r = L.chat([{"role": "user", "content": "hi"}], model="m1", api_key="k")
    assert (r.text, r.model, r.tokens) == ("Hello", "m1", 321)
    assert seen["url"] == L.GROQ_URL and seen["headers"]["Authorization"] == "Bearer k"
    assert seen["json"]["model"] == "m1" and seen["json"]["max_completion_tokens"] == 600 and "reasoning_effort" not in seen["json"] and seen["timeout"] > 0


@pytest.mark.parametrize("resp,kind", [(Resp(429, headers={"retry-after": "7"}), "rate_limited"), (Resp(401), "auth"), (Resp(403), "auth"),
                                       (Resp(500), "unavailable"), (Resp(503), "unavailable"), (Resp(400), "bad_response"),
                                       (Resp(200, bad_json=True), "bad_response"), (Resp(200, {"choices": []}), "bad_response"),
                                       (Resp(200, {"choices": [{"message": {"content": "  "}}]}), "bad_response")])
def test_errors_are_classified(monkeypatch, resp, kind):
    _post(monkeypatch, resp)
    with pytest.raises(L.LLMError) as e:
        L.chat([], model="m", api_key="k")
    assert e.value.kind == kind
    if kind == "rate_limited":
        assert e.value.retry_after == 7.0


@pytest.mark.parametrize("exc", [requests.Timeout(), requests.ConnectionError("x")])
def test_network_failures_are_unavailable(monkeypatch, exc):
    _post(monkeypatch, exc=exc)
    with pytest.raises(L.LLMError) as e:
        L.chat([], model="m", api_key="k")
    assert e.value.kind == "unavailable"


def test_the_api_key_never_appears_in_an_error_message(monkeypatch):
    _post(monkeypatch, exc=requests.ConnectionError("failed for key secret-key-123"))
    with pytest.raises(L.LLMError) as e:
        L.chat([], model="m", api_key="secret-key-123")
    assert "secret-key-123" not in str(e.value)


def test_provider_error_text_is_included_for_the_operator_but_not_the_key(monkeypatch):
    _post(monkeypatch, Resp(400, {"error": {"message": "The model `old-model` has been decommissioned"}}))
    with pytest.raises(L.LLMError) as e:
        L.chat([], model="old-model", api_key="secret-key-123")
    assert "HTTP 400" in str(e.value) and "decommissioned" in str(e.value) and "secret-key-123" not in str(e.value)


def test_reasoning_models_get_low_effort_and_extra_room(monkeypatch):
    seen = _post(monkeypatch, Resp(200, OK))
    L.chat([], model="openai/gpt-oss-120b", api_key="k")
    assert seen["json"]["reasoning_effort"] == "low" and seen["json"]["max_completion_tokens"] > 600
