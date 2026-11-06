"""
Central configuration for SalaryStrat.

Works in all three places the app runs:
  * Locally            -> reads a `.env` file (or real environment variables)
  * Streamlit Cloud    -> reads values pasted into the app's "Secrets" settings
  * Tests              -> reads environment variables (e.g. DATABASE_URL=sqlite://)

NEVER hardcode a database URL or password in this file.
Lookup order for every setting: environment variable -> st.secrets -> default.
"""
import os

try:  # python-dotenv is optional; only used for local development
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # pragma: no cover
    pass


def get_setting(key: str, default=None):
    """Return a setting from env vars first, then Streamlit secrets, then default."""
    value = os.environ.get(key)
    if value not in (None, ""):
        return value
    try:
        import streamlit as st  # imported lazily so the backend works without Streamlit
        if key in st.secrets:
            return st.secrets[key]
    except Exception:  # no secrets file / streamlit not installed / not running in Streamlit
        pass
    return default


def _normalize_database_url(url: str) -> str:
    """
    Managed Postgres providers (Neon, Supabase, Render, Heroku) hand out URLs that begin
    with `postgres://` or `postgresql://`. SQLAlchemy needs the driver named explicitly,
    so rewrite them to use psycopg 3 (`postgresql+psycopg://`).
    """
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


APP_ENV = get_setting("APP_ENV", "development")  # "development" | "production"

# Local development falls back to a throwaway SQLite file so the app runs with zero setup.
# SQLite is NOT suitable for Streamlit Community Cloud (its disk is wiped on restart);
# production must set DATABASE_URL to a managed Postgres database.
_DEFAULT_DEV_URL = "sqlite:///./salarystrat_dev.db"
DATABASE_URL = _normalize_database_url(get_setting("DATABASE_URL", _DEFAULT_DEV_URL))

IS_SQLITE = DATABASE_URL.startswith("sqlite")

if APP_ENV == "production" and IS_SQLITE:
    raise RuntimeError(
        "APP_ENV is 'production' but DATABASE_URL is missing or points at SQLite. "
        "Set DATABASE_URL to your managed Postgres connection string."
    )
