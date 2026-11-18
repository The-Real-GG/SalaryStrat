"""Signed-in landing page: a welcome and one big button to the dashboard."""
import streamlit as st

from frontend import state, theme

state.require_user()
theme.hide_sidebar()

first, _last = theme.first_last(st.session_state.get("user_name"), st.session_state.get("user_email"))
st.markdown(f'<div class="ss-landing-logo">{theme.logo_img()}</div>', unsafe_allow_html=True)
st.markdown('<div style="height:4vh"></div>', unsafe_allow_html=True)
st.markdown(theme.avatar(st.session_state.get("user_picture"), first, 170), unsafe_allow_html=True)
st.markdown('<div style="height:5vh"></div>', unsafe_allow_html=True)
st.markdown(f'<h1 class="ss-hero">Welcome Back <span class="ss-accent">{theme.esc(first)}</span>!</h1>'
            '<div class="ss-underline"></div>', unsafe_allow_html=True)
with st.container(key="command"):
    st.page_link("frontend/views/dashboard.py", label="Command Your Wealth")
