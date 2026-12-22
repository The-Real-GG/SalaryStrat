"""Thin client for an OpenAI-compatible chat endpoint (Groq by default). No Streamlit, no database.

The HTTP call is isolated here so the rest of the app can be tested with a fake. Errors are mapped to a small set of
kinds the caller can act on; the raw provider response is never shown to the person."""
from dataclasses import dataclass

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


class LLMError(Exception):
    """kind: rate_limited | auth | unavailable | bad_response"""

    def __init__(self, kind: str, message: str = "", retry_after: float | None = None):
        super().__init__(message or kind)
        self.kind, self.retry_after = kind, retry_after


@dataclass
class LLMReply:
    text: str
    model: str
    tokens: int


def _provider_message(resp) -> str:
    """The provider's own error text (it never contains our key). For the operator's check script and logs only."""
    try:
        body = resp.json()
        msg = body["error"]["message"] if isinstance(body.get("error"), dict) else body.get("error") or body
    except (ValueError, KeyError, TypeError, AttributeError):
        msg = getattr(resp, "text", "") or ""
    return str(msg)[:300]


def _is_reasoning_model(model: str) -> bool:
    return model.startswith("openai/gpt-oss")


def chat(messages: list[dict], *, model: str, api_key: str, url: str = GROQ_URL, max_tokens: int = 600,
         temperature: float = 0.3, timeout: float = 25.0) -> LLMReply:
    """`max_tokens` is the length of the visible answer. Reasoning models (gpt-oss) also spend tokens thinking, which count
    toward the same limit and can leave the answer empty, so they get extra room and the lowest reasoning effort."""
    import requests
    body = {"model": model, "messages": messages, "temperature": temperature, "max_completion_tokens": max_tokens}
    if _is_reasoning_model(model):
        body["reasoning_effort"] = "low"
        body["max_completion_tokens"] = max_tokens * 2 + 400
    try:
        resp = requests.post(url, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                             json=body, timeout=timeout)
    except requests.Timeout:
        raise LLMError("unavailable", "timeout")
    except requests.RequestException as exc:
        raise LLMError("unavailable", type(exc).__name__)
    if resp.status_code == 429:
        try:
            wait = float(resp.headers.get("retry-after", ""))
        except ValueError:
            wait = None
        raise LLMError("rate_limited", "429", wait)
    if resp.status_code in (401, 403):
        raise LLMError("auth", f"HTTP {resp.status_code}: {_provider_message(resp)}")
    if resp.status_code >= 500 or resp.status_code in (408, 409):
        raise LLMError("unavailable", f"HTTP {resp.status_code}: {_provider_message(resp)}")
    if resp.status_code != 200:
        raise LLMError("bad_response", f"HTTP {resp.status_code}: {_provider_message(resp)}")
    try:
        data = resp.json()
        text = data["choices"][0]["message"]["content"]
        tokens = int((data.get("usage") or {}).get("total_tokens") or 0)
    except (ValueError, KeyError, IndexError, TypeError):
        raise LLMError("bad_response", "unreadable reply")
    if not isinstance(text, str) or not text.strip():
        raise LLMError("bad_response", "empty reply")
    return LLMReply(text.strip(), str(data.get("model") or model), tokens)
