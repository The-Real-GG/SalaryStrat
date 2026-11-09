"""
SalaryStrat: Streamlit entry point.   Run locally:  streamlit run streamlit_app.py
(Kept in the project root so `import backend...` and `import frontend...` work locally and on Streamlit Cloud.)
"""
import streamlit as st

st.set_page_config(page_title="SalaryStrat", page_icon="💰", layout="wide")

from backend.app.configuration.database import session_scope   # noqa: E402
from backend.app.repositories import portfolio_repository as portfolios   # noqa: E402
from frontend import auth   # noqa: E402

# 1. Who is this? (nothing below runs for a signed-out visitor)
user_id = auth.ensure_user()
if user_id is None:
    auth.render_login()
    st.stop()

# 2. Which plan are they looking at?
try:
    with session_scope() as db:
        plans = portfolios.list_portfolios(db, user_id) or [portfolios.create_portfolio(db, user_id)]
        plan_names = {p.id: p.name for p in plans}
except Exception:
    st.error("We couldn't load your data. Please refresh the page in a moment.")
    st.stop()

plan_ids = list(plan_names)
pending = st.session_state.pop("_select_portfolio", None)            # set by pages that create/delete plans
if pending in plan_ids:
    st.session_state["portfolio_id"] = pending
if st.session_state.get("portfolio_id") not in plan_ids:
    st.session_state["portfolio_id"] = plan_ids[0]

with st.sidebar:
    st.write(f"👤 **{st.session_state.get('user_name', '')}**")
    st.selectbox("Plan", plan_ids, format_func=plan_names.get, key="portfolio_id")

pages = [
    st.Page("frontend/views/dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page("frontend/views/portfolio.py", title="My Portfolio", icon="🧾"),
    st.Page("frontend/views/roth_ira.py", title="IRA Tracker", icon="🏦"),
    st.Page("frontend/views/account.py", title="Account", icon="⚙️"),
]
st.navigation(pages).run()
