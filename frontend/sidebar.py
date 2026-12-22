"""The side panel shown on every page except the landing pages."""
import streamlit as st

from frontend import theme

NAV = [("dashboard", "Dashboard"), ("portfolio", "My Portfolio"), ("cascade", "Next Dollar"), ("forecast", "Forecast"),
       ("learn", "Learn"), ("ira", "IRA Tracker"), ("account", "Account")]


def render(pages: dict, plans: dict[int, str]) -> None:
    """pages: {'dashboard': st.Page, ...}; plans: {plan id: plan name}."""
    first, last = theme.first_last(st.session_state.get("user_name"), st.session_state.get("user_email"))
    with st.sidebar:
        st.markdown(f'<div class="ss-side-logo">{theme.logo_img()}</div><hr class="ss-rule">', unsafe_allow_html=True)
        st.markdown(theme.avatar(st.session_state.get("user_picture"), first, 96)
                    + f'<div class="ss-side-name">{theme.esc(first)}<br>{theme.esc(last)}</div><hr class="ss-rule">',
                    unsafe_allow_html=True)
        for key, label in NAV:
            if key in pages:                                  # a page that is not registered yet is simply not listed
                st.page_link(pages[key], label=label)
        st.markdown('<hr class="ss-rule">', unsafe_allow_html=True)

        ids = list(plans)
        current = st.session_state.get("portfolio_id")
        chosen = st.selectbox("Plan", ids, index=ids.index(current) if current in ids else 0,
                              format_func=plans.get)
        st.session_state["portfolio_id"] = chosen