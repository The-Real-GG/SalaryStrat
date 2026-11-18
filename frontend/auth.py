"""
Sign-in (Google via Streamlit's built-in st.login) and the bridge to our database user.

Security model: the identity comes ONLY from st.user (a cookie Streamlit verifies with Google).
We look up / create the matching database user once per session and keep its id in
st.session_state, which lives on the server and cannot be edited from the browser. Every page and
every database call uses that id; nothing the user types can change who they are.
"""
from pathlib import Path

import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from backend.app.configuration import config
from backend.app.configuration.database import session_scope
from backend.app.repositories.errors import RepositoryError
from backend.app.scripts.seed import DEMO_EMAIL, DEMO_SUB
from backend.app.services.auth_service import login_from_claims

SESSION_KEYS = ("user_id", "auth_sub", "user_email", "user_name", "user_picture", "portfolio_id",
                "auth_error", "dev_claims", "data_version", "_flash")

PLACEHOLDERS = ("xxx", "replace-with", "your-", "<")


AUTH_KEYS = ("redirect_uri", "cookie_secret", "client_id", "client_secret", "server_metadata_url")


def auth_problems(secrets=None, cwd: Path | None = None) -> list[str]:
    """Plain-English reasons Google sign-in can't work yet (empty list = configured)."""
    secrets = st.secrets if secrets is None else secrets
    secrets_path = (cwd or Path.cwd()) / ".streamlit" / "secrets.toml"
    try:
        cfg = secrets["auth"]
    except Exception:
        if not secrets_path.exists():
            return [f"Streamlit found no secrets file at {secrets_path}. It only looks in the folder you ran "
                    "`streamlit run` from, and the folder must be named `.streamlit` (with the dot)."]
        return [f"{secrets_path} exists but has no [auth] section (check for a typo, and that the file is saved as "
                "`secrets.toml`, not `secrets.toml.txt`)."]
    problems = []
    for key in AUTH_KEYS:
        value = str(cfg.get(key, "") or "")
        if not value:
            problems.append(f"[auth] is missing `{key}`.")
        elif any(p in value.lower() for p in PLACEHOLDERS):
            problems.append(f"`{key}` still contains a placeholder value.")
    return problems


def auth_configured() -> bool:
    """True when [auth] in secrets.toml / Cloud secrets has real (non-placeholder) values."""
    return not auth_problems()


def _claims() -> dict | None:
    dev = st.session_state.get("dev_claims")
    if dev is not None:
        if config.DEV_LOGIN:
            return dev
        st.session_state.pop("dev_claims", None)         # dev login switched off: ignore any leftover
    try:
        if st.user.is_logged_in:
            return dict(st.user.to_dict())
    except Exception:
        pass
    return None


def ensure_user() -> int | None:
    """Return the database user id for the signed-in person, or None if nobody is signed in."""
    claims = _claims()
    if claims is None:
        for key in SESSION_KEYS:
            if key != "auth_error":
                st.session_state.pop(key, None)
        return None

    sub = str(claims.get("sub", ""))
    if st.session_state.get("auth_sub") != sub or st.session_state.get("user_id") is None:
        try:
            with session_scope() as db:
                user, _created = login_from_claims(db, claims)
                st.session_state.update(
                    user_id=user.id, auth_sub=sub, user_email=user.email,
                    user_name=user.name or user.email, user_picture=user.avatar_url)
            st.session_state.pop("auth_error", None)
        except RepositoryError as exc:
            st.session_state["auth_error"] = str(exc)
            return None
        except SQLAlchemyError:
            st.session_state["auth_error"] = ("Can't reach the database right now. Please try again in a moment.")
            return None
    return st.session_state["user_id"]


def dev_login() -> None:
    """Development shortcut (only reachable when config.DEV_LOGIN is on): sign in as the seeded demo user."""
    st.session_state["dev_claims"] = {"is_logged_in": True, "sub": DEMO_SUB, "email": DEMO_EMAIL,
                                      "email_verified": True, "name": "Demo User"}
    st.rerun()


def logout() -> None:
    """Forget the session and sign out of Streamlit's identity cookie."""
    was_dev = st.session_state.get("dev_claims") is not None
    for key in SESSION_KEYS:
        if key != "portfolio_id":              # a widget key: can't be modified once its widget is drawn
            st.session_state.pop(key, None)    # (it is cleared on the next run, when nobody is signed in)
    if not was_dev:
        try:
            st.logout()
            return
        except Exception:
            pass
    st.rerun()
