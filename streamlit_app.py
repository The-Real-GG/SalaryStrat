"""
SalaryStrat: Streamlit entry point.   Run locally:  streamlit run streamlit_app.py
(Kept in the project root so `import backend...` and `import frontend...` work locally and on Streamlit Cloud.)
"""
import streamlit as st

from frontend import theme   # noqa: E402  (imports Streamlit only; safe before set_page_config)

st.set_page_config(page_title="SalaryStrat", page_icon=theme.page_icon(), layout="wide",
                   initial_sidebar_state="auto")

from backend.app.configuration.database import session_scope   # noqa: E402
from backend.app.repositories import portfolio_repository as portfolios   # noqa: E402
from frontend import auth, landing, sidebar   # noqa: E402

theme.inject()

# 1. Who is this? (nothing below runs for a signed-out visitor)
user_id = auth.ensure_user()
if user_id is None:
    landing.render_signed_out()
    st.stop()

# 2. Which plan are they looking at?
try:
    with session_scope() as db:
        plans = portfolios.list_portfolios(db, user_id) or [portfolios.create_portfolio(db, user_id)]
        plan_names = {p.id: p.name for p in plans}
except Exception:
    st.error("We couldn't load your data. Please refresh the page in a moment.")
    st.stop()

pending = st.session_state.pop("_select_portfolio", None)            # set by pages that create/delete plans
if pending in plan_names:
    st.session_state["portfolio_id"] = pending
if st.session_state.get("portfolio_id") not in plan_names:
    st.session_state["portfolio_id"] = next(iter(plan_names))

# 3. Pages (our own sidebar replaces Streamlit's default menu)
home = st.Page("frontend/views/home.py", title="Home", icon="🏠", default=True)
pages = {
    "dashboard": st.Page("frontend/views/dashboard.py", title="Dashboard", icon="📊"),
    "portfolio": st.Page("frontend/views/portfolio.py", title="My Portfolio", icon="🧾"),
    "cascade": st.Page("frontend/views/cascade.py", title="Next Dollar", icon="🪜"),
    "forecast": st.Page("frontend/views/forecast.py", title="Forecast", icon="🔮"),
    "learn": st.Page("frontend/views/learn.py", title="Learn", icon="📘"),
    "ira": st.Page("frontend/views/roth_ira.py", title="IRA Tracker", icon="🏦"),
    "account": st.Page("frontend/views/account.py", title="Account", icon="⚙️"),
}
current = st.navigation([home, *pages.values()], position="hidden")
if current.title != "Home":
    sidebar.render(pages, plan_names)
current.run()
