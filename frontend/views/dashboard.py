"""Dashboard: net worth, financial-health score, funded action plan and score history."""
import pandas as pd
import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.services import analysis_service as svc
from backend.app.services.errors import IncompleteProfileError
from frontend import state
from frontend.formatting import CATEGORY_LABELS, PRIORITY_LABELS, money, months, pct, score_badge

uid = state.require_user()
pid = state.active_portfolio_id()

SUB_ORDER = ["emergency", "debt", "savings", "retirement", "insurance", "investment"]
PRIORITY_ICONS = {1: "🔴", 2: "🟠", 3: "🟡", 4: "🟢"}


@st.cache_data(ttl=300, show_spinner="Analysing your finances…")
def load_dashboard(user_id: int, portfolio_id: int, version: int) -> dict:
    """
    Cached per (user, plan, data version): the version changes after every save, so edits show up
    immediately; otherwise the database isn't hit again for 5 minutes.
    """
    with session_scope() as db:
        overview = svc.get_overview(db, user_id, portfolio_id)
        try:
            result = svc.run_analysis(db, user_id, portfolio_id)
        except IncompleteProfileError as exc:
            return {"overview": overview, "problems": exc.problems, "result": None, "history": []}
        history = svc.get_score_history(db, user_id, portfolio_id)
    return {"overview": overview, "problems": [], "result": result.to_dict(), "history": history}


def details(domains: dict) -> None:
    emergency, debt = domains.get("emergency_fund", {}), domains.get("debt", {})
    savings, retirement = domains.get("savings", {}), domains.get("retirement", {})
    insurance, investment = domains.get("insurance", {}), domains.get("investment", {})

    st.markdown("**Emergency reserve**")
    st.write(f"{emergency.get('current_months_covered', 0):g} months covered of a {emergency.get('target_months', 0):g}-month target "
             f"({emergency.get('target_source', '')}). Short by {money(emergency.get('shortfall', 0))}; "
             f"at your current surplus that takes {months(emergency.get('months_to_reach_target'))}.")
    st.markdown("**Debt**")
    st.write(f"{money(debt.get('total_debt_balance', 0))} owed, {money(debt.get('total_minimum_payments', 0))}/mo in payments. "
             f"Debt-to-income {pct(debt.get('dti_ratio'))} of {debt.get('dti_basis', 'gross')} income ({debt.get('dti_status', '')}). "
             f"High-interest balance: {money(debt.get('toxic_balance', 0))}.")
    st.markdown("**Savings**")
    st.write(f"Saving {pct(savings.get('effective_savings_rate'))} of income against a {pct(savings.get('target_savings_rate'))} target "
             f"({savings.get('status', '')}). Monthly surplus after expenses and debt payments: {money(savings.get('post_tax_surplus', 0))}.")
    st.markdown("**Retirement**")
    st.write(f"Projected {money(retirement.get('total_projected_nest_egg', 0))} (in today's dollars) vs a "
             f"{money(retirement.get('target_nest_egg', 0))} target: {retirement.get('status', '')}. "
             f"Employer match received: {money(retirement.get('total_employer_monthly_match', 0), True)}/mo.")
    st.markdown("**Insurance**")
    life, dis, health = (insurance.get("life_insurance", {}), insurance.get("disability_insurance", {}),
                         insurance.get("health_insurance", {}))
    st.write(f"Life: {life.get('status', '—')} (gap {money(life.get('shortfall', 0))}). "
             f"Disability: {dis.get('status', '—')} (gap {money(dis.get('shortfall', 0))}/mo). Health: {health.get('status', '—')}.")
    if investment and investment.get("status") != "No Investment Data":
        st.markdown("**Investments**")
        table = pd.DataFrame({"You hold": investment["actual_allocation"], "Target for your age": investment["target_allocation"]})
        st.dataframe((table * 100).round(1).astype(str) + "%")
        st.caption(f"Status: {investment.get('status')}.")


# ============================================================================ page
st.title("Dashboard")
state.show_flash()
data = load_dashboard(uid, pid, state.data_version())
overview, result = data["overview"], data["result"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Net worth", money(overview["net_worth"]))
c2.metric("Monthly surplus", money(overview["monthly_surplus"]), help="Take-home income minus expenses and debt payments")
c3.metric("Total assets", money(overview["total_assets"]))
c4.metric("Total debt", money(overview["total_debt"]))

if result is None:
    st.warning("Complete these details to see your financial-health score:")
    for problem in data["problems"]:
        st.write(f"• {problem['message']}")
    st.page_link("frontend/views/portfolio.py", label="Go to My Portfolio", icon="🧾")
    st.stop()

st.divider()
left, right = st.columns([1, 2])
with left:
    st.subheader("Financial health")
    st.metric("Score", f"{result['composite_score']:.1f} / 100", delta=result["grade"], delta_color="off")
    st.progress(min(1.0, result["composite_score"] / 100))
    st.write(f"**Biggest drag on your score:** {result['primary_bottleneck']}")
    if st.button("Re-run analysis"):
        with session_scope() as db:
            svc.run_analysis(db, uid, pid, force=True)
        state.bump_data_version()
        st.rerun()
with right:
    st.subheader("Score breakdown")
    for key in SUB_ORDER:
        label = CATEGORY_LABELS[key]
        if key in result["sub_scores"]:
            score = result["sub_scores"][key]
            lost = result["points_lost"].get(key, 0.0)
            st.write(f"{score_badge(score)} **{label}** — {score:.0f}/100 · costs {lost:.1f} points")
            st.progress(min(1.0, score / 100))
        else:
            st.write(f"⚪ **{label}** — not scored: {result['unscored'].get(key, 'not enough data')}")

st.divider()
st.subheader("Your action plan")
plan = result["plan_summary"]
if plan:
    st.write(f"Monthly surplus: **{money(plan.get('monthly_surplus', 0), True)}** · assigned below: "
             f"**{money(plan.get('total_allocated', 0), True)}** · still unfunded: **{money(plan.get('unfunded_monthly_needs', 0), True)}**")
if not result["recommendations"]:
    st.success("Nothing urgent. You're in good shape.")
for action in result["recommendations"]:
    icon = PRIORITY_ICONS.get(action["priority"], "•")
    with st.expander(f"{icon} {action['title']} ({PRIORITY_LABELS.get(action['priority'], '')})", expanded=action["priority"] == 1):
        st.write(action["action_description"])
        if action["monthly_need"] > 0:
            st.write(f"**Needed:** {money(action['monthly_need'], True)}/mo · **Funded from your surplus:** "
                     f"{money(action['target_monthly_allocation'], True)}/mo")
        st.caption(f"Improves: {action['impacted_metric']}")

with st.expander("Details behind each score"):
    details(result["domains"])

history = data["history"]
if len(history) >= 2:
    st.subheader("Score over time")
    frame = pd.DataFrame(history)
    st.line_chart(frame.set_index("created_at")["composite_score"])

with st.expander("How this was calculated (assumptions)"):
    for line in result["assumptions"]:
        st.write(f"• {line}")
    for note in result["notes"]:
        st.write(f"• {note}")
st.caption("SalaryStrat provides general educational information, not financial, tax or legal advice.")
