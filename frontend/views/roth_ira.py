"""IRA tracker (Roth and Traditional): contribution limits, the five-year rule, withdrawal what-ifs."""
import datetime

import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.repositories import roth_ira_repository as repo
from backend.app.repositories.errors import RepositoryError
from backend.app.services import ira_service
from frontend import agent_panel, state, tips
from frontend.formatting import money

uid = state.require_user()
agent_panel.mount("ira")
version = state.data_version()
TODAY = datetime.date.today()
MIN_DATE = datetime.date(1900, 1, 1)


def run(action, success: str | None = None) -> None:
    try:
        with session_scope() as db:
            message = action(db)
    except RepositoryError as exc:
        st.error(str(exc))
    else:
        state.flash("success", success or message or "Saved.")
        state.bump_data_version()
        st.rerun()


st.title("IRA Tracker")
state.show_flash()
st.caption("Track Roth and Traditional IRAs. The annual contribution limit is shared across all your IRAs. "
           "Roth IRAs also have income limits, which this page does not check.")

with session_scope() as db:
    iras = repo.list_iras(db, uid)
    statuses = {row.id: (row, ira_service.ira_status(row)) for row in iras}

with st.expander("➕ Add an IRA", expanded=not iras):
    with st.form(f"add_ira_{version}"):
        c1, c2 = st.columns(2)
        kind = c1.selectbox("Type", ["roth", "traditional"], format_func=str.title, help=tips.tip("roth_traditional"))
        born = c2.date_input("Owner birthdate", value=datetime.date(1990, 1, 1), min_value=MIN_DATE, max_value=TODAY)
        opened = c1.date_input("Account opened", value=datetime.date(2020, 1, 1), min_value=MIN_DATE, max_value=TODAY)
        contrib = c2.number_input("Contributions balance (what you've put in)", min_value=0.0, step=100.0, help=tips.tip("five_year_rule", "Contributions are the money you put in yourself."))
        earnings = c1.number_input("Earnings balance (growth)", min_value=0.0, step=100.0)
        added = st.form_submit_button("Add IRA", type="primary")
    if added:
        run(lambda db: repo.create_ira(db, uid, ira_type=kind, owner_birthdate=born, open_date=opened,
                                       contributions_balance=contrib, earnings_balance=earnings) and "IRA added.")

for ira_id, (row, status) in statuses.items():
    with st.container(border=True):
        st.subheader(f"{status['ira_type'].title()} IRA #{ira_id}")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total balance", money(status["total_balance"], True))
        m2.metric("Age", f"{status['owner_age']:.1f}")
        m3.metric("Annual limit", money(status["annual_limit"]), help=tips.tip("contribution_limit"))
        m4.metric("Left to contribute this year", money(status["remaining_this_year"], True), help=tips.tip("contribution_limit", "This is the shared yearly limit minus what you recorded."))
        st.write(f"Contributions {money(status['contributions_balance'], True)} · Earnings {money(status['earnings_balance'], True)} · "
                 f"Five-year rule {'met ✅' if status['five_year_rule_met'] else 'not yet met'} (explained in Learn)")

        a, b = st.columns(2)
        with a:
            with st.form(f"contribute_{ira_id}_{version}"):
                amount = st.number_input("Record a contribution ($)", min_value=0.0, step=100.0, key=f"c_amt_{ira_id}_{version}")
                go = st.form_submit_button("Record contribution")
            if go:
                run(lambda db: ira_service.record_contribution(db, uid, ira_id, float(amount)))
        with b:
            with st.form(f"withdraw_{ira_id}_{version}"):
                w_amount = st.number_input("What if I withdraw ($)?", min_value=0.0, step=100.0, key=f"w_amt_{ira_id}_{version}")
                sim = st.form_submit_button("Simulate withdrawal")
            if sim:
                try:
                    outcome = ira_service.simulate_withdrawal(row, float(w_amount))
                    st.info(f"**{outcome['status']}** — {outcome['source']}. (Nothing was changed.)")
                except RepositoryError as exc:
                    st.error(str(exc))

        with st.expander("Edit balances or delete"):
            with st.form(f"edit_{ira_id}_{version}"):
                new_contrib = st.number_input("Contributions balance", min_value=0.0, step=100.0, value=float(row.contributions_balance), key=f"e_c_{ira_id}_{version}")
                new_earn = st.number_input("Earnings balance", min_value=0.0, step=100.0, value=float(row.earnings_balance), key=f"e_e_{ira_id}_{version}")
                saved = st.form_submit_button("Save balances")
            if saved:
                run(lambda db: repo.update_ira(db, uid, ira_id, contributions_balance=new_contrib, earnings_balance=new_earn) and "Balances updated.")
            sure = st.checkbox("Permanently delete this IRA", key=f"del_ok_{ira_id}_{version}")
            if st.button("Delete IRA", key=f"del_{ira_id}_{version}", disabled=not sure):
                run(lambda db: repo.delete_ira(db, uid, ira_id) or "IRA deleted.")