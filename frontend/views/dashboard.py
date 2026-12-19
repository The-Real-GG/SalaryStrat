"""Dashboard: net worth, financial-health score, funded action plan and score history."""
import logging

import pandas as pd
import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.services import analysis_service as svc
from backend.app.services import budget_service
from backend.app.services.errors import IncompleteProfileError
from frontend import charts, state, theme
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
        budget = budget_service.get_budget(db, user_id, portfolio_id).to_dict()
        try:
            result = svc.run_analysis(db, user_id, portfolio_id)
        except IncompleteProfileError as exc:
            return {"overview": overview, "problems": exc.problems, "result": None, "history": [], "budget": budget}
        history = svc.get_score_history(db, user_id, portfolio_id)
    return {"overview": overview, "problems": [], "result": result.to_dict(), "history": history, "budget": budget}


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
first, _last = theme.first_last(st.session_state.get("user_name"), st.session_state.get("user_email"))
st.title(f"{first}\u2019s Dashboard")
state.show_flash()
try:
    data = load_dashboard(uid, pid, state.data_version())
except Exception:                                  # last line of defence: never show a raw error page to a visitor
    logging.getLogger(__name__).exception("Dashboard failed to load for user %s plan %s", uid, pid)
    st.error("We couldn't load your dashboard just now. Please refresh the page in a moment. "
             "Your data is safe; if this keeps happening, please let us know.")
    st.stop()
overview, result = data["overview"], data["result"]

st.markdown('<div style="height:.4rem"></div>' + theme.avatar(st.session_state.get("user_picture"), first, 170)
            + '<div style="height:1.4rem"></div>', unsafe_allow_html=True)

stats = [("Net Worth", money(overview["net_worth"])), ("Monthly Surplus", money(overview["monthly_surplus"])),
         ("Total Assets", money(overview["total_assets"])), ("Total Debt", money(overview["total_debt"]))]
for column, (label, value) in zip(st.columns(4), stats):
    column.markdown(theme.stat(label, value), unsafe_allow_html=True)
st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)

if result is None:
    st.warning("Complete these details to see your financial-health score:")
    for problem in data["problems"]:
        st.write(f"• {problem['message']}")
    st.page_link("frontend/views/portfolio.py", label="Go to My Portfolio", icon="🧾")
    st.stop()

if not result.get("saved", True):
    st.caption("Your score was calculated, but we couldn't add it to your score history this time.")

left, right = st.columns([1, 2.6], gap="large")
with left.container(key="score_left"):
    st.markdown(f'<div class="ss-score-label">Financial Health Score</div>'
                f'<div class="ss-score-value">{result["composite_score"]:.1f}/100</div>'
                f'{theme.plain_bar(result["composite_score"])}'
                f'<span class="ss-grade">{theme.esc(result["grade"])}</span>', unsafe_allow_html=True)
    if st.button("Re-run analysis \u27f3", width="stretch"):
        with session_scope() as db:
            svc.run_analysis(db, uid, pid, force=True)
        state.bump_data_version()
        st.rerun()
    st.markdown(f'<div class="ss-risk-label">Biggest Risk:</div><div class="ss-risk-value">'
                f'{theme.esc(result["primary_bottleneck"])}</div>', unsafe_allow_html=True)
with right.container(key="score_right"):
    st.markdown('<div class="ss-score-label" style="margin-bottom:.7rem">Score Breakdown</div>', unsafe_allow_html=True)
    rows = []
    for key in SUB_ORDER:
        label = CATEGORY_LABELS[key]
        if key in result["sub_scores"]:
            score = result["sub_scores"][key]
            rows.append(theme.bar(score, label, f"{score:.0f}/100 \u00b7 costs {result['points_lost'].get(key, 0.0):.1f} pts"))
        else:
            rows.append(theme.bar(0, label, f"not scored: {result['unscored'].get(key, 'not enough data')}", empty=True))
    st.markdown("".join(rows), unsafe_allow_html=True)

budget = data["budget"]
if budget["has_income"] and budget["has_items"]:
    st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)
    st.subheader("Where your money goes")
    st.markdown("".join(
        theme.bar(min((b["share"] or 0) * 100, 100), b["label"],
                  f"{money(b['amount'])} \u00b7 {pct(b['share'], 0)} of take-home \u00b7 target {pct(b['target_share'], 0)}")
        for b in budget["buckets"]), unsafe_allow_html=True)
    st.caption(budget["observations"][0] if budget["observations"] else "")
    st.caption("Edit your spending and targets on My Portfolio \u2192 Budget.")

st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)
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
    stamps = [h["created_at"] for h in history]                       # oldest first
    picks = st.select_slider("Time range", options=list(range(len(history))), value=(0, len(history) - 1),
                             format_func=lambda i: f"#{i + 1} \u00b7 {stamps[i]:%b %d}")
    shown = history[picks[0]: picks[1] + 1]
    frame = pd.DataFrame({"created_at": [h["created_at"].isoformat() for h in shown],
                          "composite_score": [h["composite_score"] for h in shown]})
    st.altair_chart(charts.score_history_chart(frame), width="stretch", theme=None)
    st.caption("Dashed lines mark Fair (60), Good (75) and Excellent (90). Drag or scroll on the chart to move through time.")

with st.expander("How this was calculated (assumptions)"):
    for line in result["assumptions"]:
        st.write(f"• {line}")
    for note in result["notes"]:
        st.write(f"• {note}")
st.caption("SalaryStrat provides general educational information, not financial, tax or legal advice.")