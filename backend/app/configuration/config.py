"""
Central configuration for SalaryStrat.

Works in all three places the app runs:
  * Locally            -> reads `.env` in the project root (or real environment variables)
  * Streamlit Cloud    -> reads values pasted into the app's "Secrets" settings
  * Tests              -> reads environment variables (e.g. DATABASE_URL=sqlite://)

NEVER hardcode a database URL or password in this file.
Lookup order for every setting: environment variable (incl. .env) -> Streamlit secrets -> default.

Run `python -m backend.app.scripts.check_db` any time to see exactly where the database
setting came from and whether the connection works.
"""
import os
from pathlib import Path
from urllib.parse import urlsplit

# backend/app/configuration/config.py  ->  project root is three folders up
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"
SECRETS_FILE = PROJECT_ROOT / ".streamlit" / "secrets.toml"

# ---- 1. .env (local development) -------------------------------------------------------
DOTENV_STATUS = "no .env file found at " + str(ENV_FILE)
if ENV_FILE.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(ENV_FILE)
        DOTENV_STATUS = f"loaded {ENV_FILE}"
    except ImportError:
        DOTENV_STATUS = (f"{ENV_FILE} exists but python-dotenv is NOT installed, so it was ignored. "
                         "Fix: pip install -r requirements-dev.txt")


# ---- 2. Streamlit secrets (Streamlit Cloud, or .streamlit/secrets.toml locally) ---------
def _secret(key: str):
    try:
        import streamlit as st  # lazy: the backend also works without Streamlit installed
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    try:  # fallback: read the local secrets file directly (top-level keys only)
        import tomllib
        if SECRETS_FILE.exists():
            return tomllib.loads(SECRETS_FILE.read_text()).get(key)
    except Exception:
        pass
    return None


def get_setting_with_source(key: str, default=None):
    value = os.environ.get(key)
    if value not in (None, ""):
        return value, ".env / environment variable"
    value = _secret(key)
    if value not in (None, ""):
        return value, "Streamlit secrets"
    return default, "built-in default"


def get_setting(key: str, default=None):
    return get_setting_with_source(key, default)[0]


def _normalize_database_url(url: str) -> str:
    """
    Managed Postgres providers (Neon, Supabase, Render, Heroku) hand out URLs that begin
    with `postgres://` or `postgresql://`. SQLAlchemy needs the driver named explicitly,
    so rewrite them to use psycopg 3 (`postgresql+psycopg://`).
    """
    url = url.strip().strip('"').strip("'")
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


APP_ENV = get_setting("APP_ENV", "development")  # "development" | "production"

from backend.app.configuration import logging_setup as _logging_setup  # noqa: E402  (after settings exist)
_logging_setup.configure()

# Local development falls back to a throwaway SQLite file so the app runs with zero setup.
# SQLite is NOT suitable for Streamlit Community Cloud (its disk is wiped on restart);
# production must set DATABASE_URL to a managed Postgres database.
_DEFAULT_DEV_URL = "sqlite:///./salarystrat_dev.db"
_raw_url, DATABASE_SOURCE = get_setting_with_source("DATABASE_URL", _DEFAULT_DEV_URL)
DATABASE_URL = _normalize_database_url(_raw_url)
IS_SQLITE = DATABASE_URL.startswith("sqlite")

if APP_ENV == "production" and IS_SQLITE:
    raise RuntimeError(
        "APP_ENV is 'production' but DATABASE_URL is missing or points at SQLite. "
        "Set DATABASE_URL to your managed Postgres connection string."
    )


# Local-development shortcut: lets you click "Continue as demo user" instead of signing in with
# Google. Only honoured when APP_ENV is not "production", so it cannot be switched on in a deployment
# that is correctly configured.
DEV_LOGIN = (APP_ENV != "production"
             and str(get_setting("DEV_LOGIN", "")).strip().lower() in {"1", "true", "yes", "on"})


def describe_database() -> str:
    """Human-readable summary that never includes the password."""
    if IS_SQLITE:
        return f"SQLite file ({DATABASE_URL}) [source: {DATABASE_SOURCE}]"
    parts = urlsplit(DATABASE_URL)
    return (f"{parts.scheme} user={parts.username} host={parts.hostname} port={parts.port} "
            f"db={parts.path.lstrip('/')} [source: {DATABASE_SOURCE}]")


def require_real_database() -> None:
    """
    Call at the top of scripts that WRITE to the database (migrations, seeding).
    Stops with a clear explanation instead of silently using the local SQLite fallback.
    Set ALLOW_SQLITE=1 if you really do want SQLite.
    """
    if IS_SQLITE and os.environ.get("ALLOW_SQLITE") != "1":
        raise SystemExit(
            "\nSTOPPED: no DATABASE_URL was found, so the app would use a throwaway local SQLite file "
            "instead of Supabase.\n"
            f"  - .env status: {DOTENV_STATUS}\n"
            f"  - Streamlit secrets file: {SECRETS_FILE} ({'exists' if SECRETS_FILE.exists() else 'missing'})\n"
            "  - The variable must be named exactly DATABASE_URL.\n"
            "Run `python -m backend.app.scripts.check_db` for details.\n"
        )
    print(f"Using database: {describe_database()}")

# ---- Public details shown on the Privacy / Terms text (Step 15). Set these in Streamlit secrets. -------------------
LEGAL_NAME = str(get_setting("LEGAL_NAME", "") or "").strip()
SUPPORT_EMAIL = str(get_setting("SUPPORT_EMAIL", "") or "").strip()
APP_URL = str(get_setting("APP_URL", "") or "").strip()

# Database pool sizes. Supabase's Session pooler allows a limited number of connections on the free plan, and Streamlit
# serves every visitor from one process, so keep these small.
def _int_setting(key: str, default: int) -> int:
    try:
        return max(1, int(float(get_setting(key, default))))
    except (TypeError, ValueError):
        return default


DB_POOL_SIZE = _int_setting("DB_POOL_SIZE", 3)
DB_MAX_OVERFLOW = _int_setting("DB_MAX_OVERFLOW", 2)
