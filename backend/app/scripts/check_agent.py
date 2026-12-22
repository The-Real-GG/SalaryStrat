"""Check the AI assistant setup with one real call:  python -m backend.app.scripts.check_agent
Reads AGENT_ENABLED, GROQ_API_KEY, AGENT_MODEL, AGENT_FALLBACK_MODEL from .env / environment / Streamlit secrets."""
from backend.app.services import agent_service, llm_client


def main() -> None:
    s = agent_service.settings()
    print(f"AGENT_ENABLED: {s['enabled']}   key set: {bool(s['api_key'])}   model: {s['model']}   fallback: {s['fallback'] or '-'}")
    print(f"Daily limit per person: {s['user_limit']}   global daily cap: {s['global_limit']}")
    if not s["api_key"]:
        raise SystemExit("GROQ_API_KEY is missing. Create a free key at https://console.groq.com and add it to your secrets.")
    for model in [m for m in (s["model"], s["fallback"]) if m]:
        try:
            r = llm_client.chat([{"role": "user", "content": "Reply with the single word OK."}], model=model, api_key=s["api_key"], max_tokens=50)
            print(f"  {model}: works ({r.tokens} tokens) -> {r.text!r}")
        except llm_client.LLMError as exc:
            print(f"  {model}: FAILED ({exc.kind}) {exc}")
            print("    auth = key rejected; bad_response = Groq refused the request (the text above says why, often a retired model "
                  "name: pick a current one from your Groq console and set AGENT_MODEL).")


if __name__ == "__main__":
    main()
