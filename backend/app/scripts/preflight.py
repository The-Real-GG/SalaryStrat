"""Pre-launch checker (Step 15). Run it on YOUR computer, with your production settings, before and after deploying:

    python -m backend.app.scripts.preflight --secrets path/to/production-secrets.toml
    (or, with no flag, it checks the settings your computer would normally use)

It only READS. It prints PASS / WARN / FAIL lines and exits with 1 if anything FAILs. It never prints a secret."""
import sys
from urllib.parse import urlsplit

PLACEHOLDERS = ("xxx", "replace-with", "replace_with", "your-", "your name", "<", "example.com", "[your")


def _is_placeholder(value: str) -> bool:
    v = (value or "").lower()
    return not v or any(p in v for p in PLACEHOLDERS)


def check_settings(*, app_env, database_url, dev_login_raw, auth, legal_name, support_email, app_url,
                   agent_enabled, groq_key) -> list[tuple[str, str]]:
    """Pure function: returns [(level, message)] where level is PASS, WARN or FAIL."""
    out: list[tuple[str, str]] = []
    add = lambda level, msg: out.append((level, msg))      # noqa: E731

    add("PASS" if app_env == "production" else "FAIL", "APP_ENV is 'production'." if app_env == "production"
        else f"APP_ENV is '{app_env}', it must be exactly production.")
    if str(dev_login_raw or "").strip().lower() in {"1", "true", "yes", "on"}:
        add("FAIL", "DEV_LOGIN is set. Remove it from the production secrets (it is ignored in production, but it must not be there).")
    else:
        add("PASS", "DEV_LOGIN is not set.")

    bad_url = False
    try:
        url = urlsplit(database_url or "")
        _ = url.port
    except ValueError:
        url, bad_url = urlsplit(""), True
    if bad_url:
        add("FAIL", "DATABASE_URL is not a valid URL. Most often the password still has its [YOUR-PASSWORD] brackets, or a special "
                    "character (@ : / ? #) in the password is not URL-encoded.")
    elif not database_url or database_url.startswith("sqlite"):
        add("FAIL", "DATABASE_URL is missing or SQLite. Production needs your Supabase Postgres URL.")
    else:
        host = url.hostname or ""
        if host.startswith("db.") and host.endswith(".supabase.co"):
            add("FAIL", "DATABASE_URL uses Supabase's DIRECT connection (db.<ref>.supabase.co). Streamlit Cloud cannot reach it (IPv6 only). "
                        "Use the Session pooler string (host ends in pooler.supabase.com, user postgres.<project-ref>, port 5432).")
        elif "pooler.supabase.com" in host:
            add("PASS", f"DATABASE_URL uses the Supabase pooler (port {url.port}).")
            if url.port == 6543:
                add("WARN", "Port 6543 is the Transaction pooler. It works (the app turns prepared statements off), but the Session pooler, port 5432, is the plan.")
        else:
            add("WARN", f"DATABASE_URL host '{host}' is not a Supabase pooler. Fine if you meant it, otherwise double-check.")
        if not url.password:
            add("FAIL", "DATABASE_URL has no password in it.")

    missing = [k for k in ("redirect_uri", "cookie_secret", "client_id", "client_secret", "server_metadata_url")
               if _is_placeholder(str((auth or {}).get(k, "")))]
    if missing:
        add("FAIL", "[auth] is missing or has placeholder values for: " + ", ".join(missing) + ".")
    else:
        ru = str(auth["redirect_uri"])
        if not ru.startswith("https://") or not ru.endswith("/oauth2callback"):
            add("FAIL", f"[auth] redirect_uri must be https://<your-app>.streamlit.app/oauth2callback (got {ru}).")
        elif "localhost" in ru or "127.0.0.1" in ru:
            add("FAIL", "[auth] redirect_uri still points at localhost.")
        else:
            add("PASS", "[auth] redirect_uri looks right for production.")
        if len(str(auth["cookie_secret"])) < 24:
            add("FAIL", "[auth] cookie_secret is short. Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(32))\"")
        else:
            add("PASS", "[auth] cookie_secret is long enough.")
        if str(auth["server_metadata_url"]) != "https://accounts.google.com/.well-known/openid-configuration":
            add("WARN", "[auth] server_metadata_url is not Google's standard address.")

    for name, val in (("LEGAL_NAME", legal_name), ("SUPPORT_EMAIL", support_email)):
        add("PASS" if not _is_placeholder(val) else "WARN", f"{name} is set." if not _is_placeholder(val)
            else f"{name} is empty or a placeholder. The Privacy and Terms text will show a generic fallback. Set it in secrets.")
    if support_email and "@" not in support_email:
        add("WARN", "SUPPORT_EMAIL does not look like an e-mail address.")
    add("PASS" if app_url.startswith("https://") else "WARN", "APP_URL is set." if app_url.startswith("https://")
        else "APP_URL is not set (optional, only used in documents).")

    if str(agent_enabled).strip().lower() in {"1", "true", "yes", "on"}:
        key_ok = not _is_placeholder(str(groq_key or ""))
        add("PASS" if key_ok else "FAIL", "AI assistant is on and a GROQ_API_KEY is set." if key_ok
            else "AGENT_ENABLED is on but GROQ_API_KEY is missing; the assistant would silently be unavailable.")
    else:
        add("PASS", "AI assistant is off (AGENT_ENABLED not set).")
    return out


def check_database(engine, head_revision: str) -> list[tuple[str, str]]:
    """Connects and checks: reachable, migrations at head, row-level security on every table in the public schema."""
    from sqlalchemy import text
    out: list[tuple[str, str]] = []
    try:
        with engine.connect() as conn:
            conn.execute(text("select 1"))
            out.append(("PASS", "Database connection works."))
            current = conn.execute(text("select version_num from alembic_version")).scalar()
            out.append(("PASS" if current == head_revision else "FAIL",
                        f"Migrations are at {current}." if current == head_revision
                        else f"Migrations are at {current}, but the code expects {head_revision}. Run: alembic upgrade head"))
            if conn.dialect.name == "postgresql":
                rows = conn.execute(text(
                    "select c.relname, c.relrowsecurity from pg_class c join pg_namespace n on n.oid=c.relnamespace "
                    "where n.nspname='public' and c.relkind='r' and c.relname <> 'alembic_version' order by 1")).all()
                open_tables = [r[0] for r in rows if not r[1]]
                out.append(("PASS" if rows and not open_tables else "FAIL",
                            f"Row-level security is ON for all {len(rows)} tables." if rows and not open_tables
                            else "Row-level security is OFF for: " + (", ".join(open_tables) or "(no tables found)")
                            + ". In Supabase's SQL editor run: ALTER TABLE <name> ENABLE ROW LEVEL SECURITY;"))
                policies = conn.execute(text("select count(*) from pg_policies where schemaname='public'")).scalar()
                out.append(("PASS", f"{policies} row-level-security policies defined (none is fine: the app connects as a trusted "
                                    "server role, and the public API key is then locked out of every table)."))
    except Exception as exc:                       # noqa: BLE001 - we want a friendly line, not a traceback
        out.append(("FAIL", f"Could not check the database: {type(exc).__name__}. Check DATABASE_URL and your network."))
    return out


def _head_revision() -> str:
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    return ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()


def _load_secrets_file(path: str) -> dict:
    """--secrets FILE: check a copy of your production secrets without touching your everyday .streamlit/secrets.toml."""
    import os
    import tomllib
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    for key, value in data.items():
        if not isinstance(value, dict):
            os.environ[key] = str(value)       # config reads the environment first
    return dict(data.get("auth", {}))


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    auth: dict = {}
    if "--secrets" in argv:
        auth = _load_secrets_file(argv[argv.index("--secrets") + 1])
    from backend.app.configuration import config
    from backend.app.configuration.database import engine
    if not auth:
        try:
            import streamlit as st
            auth = dict(st.secrets.get("auth", {}))
        except Exception:
            auth = {}
    if not auth:
        try:
            import tomllib
            auth = tomllib.loads(config.SECRETS_FILE.read_text()).get("auth", {}) if config.SECRETS_FILE.exists() else {}
        except Exception:
            auth = {}
    results = check_settings(
        app_env=config.APP_ENV, database_url=config.DATABASE_URL, dev_login_raw=config.get_setting("DEV_LOGIN", ""),
        auth=auth, legal_name=config.LEGAL_NAME, support_email=config.SUPPORT_EMAIL, app_url=config.APP_URL,
        agent_enabled=config.get_setting("AGENT_ENABLED", ""), groq_key=config.get_setting("GROQ_API_KEY", ""))
    results += check_database(engine, _head_revision())
    for level, msg in results:
        print(f"{level:4}  {msg}")
    fails = sum(1 for lv, _ in results if lv == "FAIL")
    warns = sum(1 for lv, _ in results if lv == "WARN")
    print(f"\n{fails} problem(s) to fix, {warns} warning(s)." if fails or warns else "\nAll checks passed. Ready to launch.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
