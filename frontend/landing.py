"""The signed-out landing page: logo, tagline and the Google sign-in button."""
import streamlit as st

from backend.app.configuration import config
from frontend import auth, legal, theme


def render_signed_out() -> None:
    theme.hide_sidebar()
    st.markdown(f'<div class="ss-landing-logo">{theme.logo_img()}</div>', unsafe_allow_html=True)
    st.markdown('<div style="height:27vh"></div>', unsafe_allow_html=True)
    st.markdown('<h1 class="ss-hero">Every dollar in its perfect place.</h1><div class="ss-underline"></div>',
                unsafe_allow_html=True)

    error = st.session_state.get("auth_error")
    if error:
        st.error(error)
        if st.button("Sign out and try another account"):
            auth.logout()

    problems = auth.auth_problems()
    if not problems:
        with st.container(key="google_login"):
            if st.button("Sign in with Google", key="google_btn"):
                st.login()                      # sends the visitor to Google's real sign-in page
    else:
        bullets = "\n".join(f"- {p}" for p in problems)
        if config.DEV_LOGIN:
            st.markdown('<div class="ss-setup-help">', unsafe_allow_html=True)
            st.caption("Google sign-in is not set up yet:\n\n" + bullets)
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.warning("Google sign-in isn't configured yet. Add an [auth] section to `.streamlit/secrets.toml` "
                       "(see `.streamlit/secrets.toml.example`) or to your app's Secrets on Streamlit Cloud.\n\n" + bullets)

    if config.DEV_LOGIN:
        st.markdown('<div class="ss-dev-note">Development mode (DEV_LOGIN is on; never available in production)</div>',
                    unsafe_allow_html=True)
        with st.container(key="dev_login"):
            if st.button("Continue as demo user"):
                auth.dev_login()

    st.markdown('<div style="height:3rem"></div>', unsafe_allow_html=True)
    st.caption("By signing in you agree to the terms below and confirm you are 18 or older. SalaryStrat is educational, not financial advice.")
    legal.legal_sections()
