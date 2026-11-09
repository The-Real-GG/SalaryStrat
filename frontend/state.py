"""Session-state helpers: current user, data version (cache busting), flash messages."""
import streamlit as st


def require_user() -> int:
    """The signed-in user's database id. Pages call this first; with no user the page stops."""
    uid = st.session_state.get("user_id")
    if uid is None:
        st.warning("Please sign in.")
        st.stop()
    return uid


def active_portfolio_id() -> int:
    pid = st.session_state.get("portfolio_id")
    if pid is None:
        st.warning("No plan selected.")
        st.stop()
    return pid


def data_version() -> int:
    """Bumped after every save; part of cache keys so cached reads refresh immediately."""
    return st.session_state.get("data_version", 0)


def bump_data_version() -> None:
    st.session_state["data_version"] = data_version() + 1


def flash(kind: str, message: str) -> None:
    """Show a message on the next run (survives st.rerun())."""
    st.session_state["_flash"] = (kind, message)


def show_flash() -> None:
    item = st.session_state.pop("_flash", None)
    if item:
        kind, message = item
        {"success": st.success, "error": st.error, "info": st.info, "warning": st.warning}.get(kind, st.info)(message)
