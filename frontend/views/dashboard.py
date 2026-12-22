"""Dashboard: net worth, financial-health score, funded action plan and score history."""
import logging

import pandas as pd
import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.services import analysis_service as svc
from backend.app.financial_engine import verified_scores as VS
from backend.app.models import choices as C
from backend.app.repositories.errors import RepositoryError
from backend.app.services import budget_service
from backend.app.services import scoring_service as scoring
from backend.app.services.errors import IncompleteProfileError
from backend.app.education.why import WHY
from frontend import agent_panel, charts, kelly_card, state, theme, tips
from frontend.formatting import CATEGORY_LABELS, category_display, PRIORITY_LABELS, money, months, pct, score_badge

uid = state.require_user()
pid = state.active_portfolio_id()
agent_panel.mount("dashboard")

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
        benchmark = scoring.run_benchmark(db, user_id, portfolio_id)
        scores = {"benchmark": benchmark,
                  "benchmark_history": scoring.benchmark_history(db, user_id, portfolio_id),
                  "cfpb_history": scoring.wellbeing_history(db, user_id),
                  "comparison": [r.__dict__ | {"note": r.note} for r in scoring.compare(result.sub_scores, benchmark)]}
    return {"overview": overview, "problems": [], "result": result.to_dict(), "history": history, "budget": budget,
            "scores": scores}


def details(domains: dict) -> None:
    emergency, debt = domains.get("emergency_fund", {}), domains.get("debt", {})
    savings, retirement = domains.get("savings", {}), domains.get("retirement", {})
    insurance, investment = domains.get("insurance", {}), domains.get("investment", {})

    st.markdown("**Emergency savings**")
    st.write(f"{emergency.get('current_months_covered', 0):g} months covered of a {emergency.get('target_months', 0):g}-month target "
             f"({emergency.get('target_source', '')}). Short by {money(emergency.get('shortfall', 0))}; "
             f"at your current surplus that takes {months(emergency.get('months_to_reach_target'))}.")
    st.markdown("**Debt**")
    st.write(f"{money(debt.get('total_debt_balance', 0))} owed, {money(debt.get('total_minimum_payments', 0))}/mo in payments. "
             f"Debt payments take {pct(debt.get('dti_ratio'))} of your {debt.get('dti_basis', 'gross')} income, your debt-to-income ratio ({debt.get('dti_status', '')}). "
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

stats = [("Net Worth", money(overview["net_worth"]), "net_worth"), ("Monthly Surplus", money(overview["monthly_surplus"]), "monthly_surplus"),
         ("Total Assets", money(overview["total_assets"]), "assets"), ("Total Debt", money(overview["total_debt"]), "debt")]
for column, (label, value, key) in zip(st.columns(4), stats):
    column.markdown(theme.stat(label, value, tips.plain(key)), unsafe_allow_html=True)
st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)

if result is None:
    st.warning("Complete these details to see your financial-health score:")
    for problem in data["problems"]:
        st.write(f"• {problem['message']}")
    st.page_link("frontend/views/portfolio.py", label="Go to My Portfolio", icon="🧾")
    st.stop()

if not result.get("saved", True):
    st.caption("Your score was calculated, but we couldn't add it to your score history this time.")

METHOD_IDS = [k for k, _ in C.SCORE_METHOD_CHOICES]
METHOD_LABELS = dict(C.SCORE_METHOD_CHOICES)
STATUS_TEXT = {"strong": "On target", "ok": "Close", "weak": "Needs attention", "unscored": "Not scored"}


def history_chart(history: list[dict], guides: bool, caption: str) -> None:
    if len(history) < 2:
        return
    st.subheader("Score over time")
    frame = pd.DataFrame({"created_at": [h["created_at"].isoformat() for h in history],
                          "composite_score": [h["composite_score"] for h in history]})
    st.altair_chart(charts.score_history_chart(frame, guides=guides), width="stretch", theme=None)
    st.caption(caption)


def comparison_section(rows: list[dict]) -> None:
    with st.expander("Compare the SalaryStrat score with the Benchmark scorecard"):
        for r in rows:
            mine = "not scored" if r["salarystrat"] is None else f"{r['salarystrat']:.0f}"
            theirs = "not scored" if r["benchmark"] is None else f"{r['benchmark']:.0f}"
            st.markdown(f"**{theme.esc(r['theme'])}**: SalaryStrat {mine} \u00b7 Benchmark {theirs} \u00b7 {theme.esc(r['note'])}",
                        unsafe_allow_html=True)
        st.caption("Bands: 75+ strong, 50-75 close, under 50 weak. The two methods use different targets, so they can differ "
                   "without either being wrong.")


def benchmark_panel(scores: dict) -> None:
    b = scores["benchmark"]
    left, right = st.columns([1, 2.6], gap="large")
    with left.container(key="score_left"):
        if b["score"] is None:
            st.markdown('<div class="ss-score-label">Benchmark Scorecard</div><div class="ss-score-value">Not scored</div>',
                        unsafe_allow_html=True)
            st.caption("Add more of your finances to score at least one ratio.")
        else:
            st.markdown(f'<div class="ss-score-label">Benchmark Scorecard</div>'
                        f'<div class="ss-score-value">{b["score"]:.1f}/100</div>{theme.plain_bar(b["score"])}'
                        f'<span class="ss-grade">{theme.esc(b["grade"])}</span>', unsafe_allow_html=True)
    with right.container(key="score_right"):
        st.markdown('<div class="ss-score-label" style="margin-bottom:.7rem">Ratios vs. published targets</div>', unsafe_allow_html=True)
        rows = []
        for r in b["ratios"]:
            if r["score"] is None:
                rows.append(theme.bar(0, r["label"], f"not scored: {r['reason']}", empty=True))
            else:
                rows.append(theme.bar(r["score"], r["label"], f"{r['value_text']} \u00b7 target {r['target']}"))
        st.markdown("".join(rows), unsafe_allow_html=True)
    with st.expander("How this score is calculated, and where each target comes from"):
        st.write("Each ratio is scored 0-100 against a published target, and the score is the plain average of the ratios "
                 "that could be scored. Ratios with missing data are left out, never counted as zero.")
        for r in b["ratios"]:
            st.markdown(f"**{theme.esc(r['label'])}**: target {theme.esc(r['target'])}", unsafe_allow_html=True)
            st.write(f"Published: {r['published']}")
            st.write(f"Our interpretation: {r['interpretation']}")
            st.markdown(f"Source: [{r['source']}]({r['url']})")
    history_chart(scores["benchmark_history"], True, "Benchmark scores only. Dashed lines mark Fair (60), Good (75) and Excellent (90).")


def cfpb_panel(scores: dict) -> None:
    history = scores["cfpb_history"]
    latest = history[-1] if history else None
    left, right = st.columns([1, 2.6], gap="large")
    with left.container(key="score_left"):
        if latest:
            st.markdown(f'<div class="ss-score-label">Financial Well-Being</div><div class="ss-score-value">{latest["composite_score"]:.0f}/100</div>'
                        f'{theme.plain_bar(latest["composite_score"])}<span class="ss-grade">CFPB scale</span>', unsafe_allow_html=True)
            st.caption(f"Taken {latest['created_at']:%b %d, %Y}")
        else:
            st.markdown('<div class="ss-score-label">Financial Well-Being</div><div class="ss-score-value">Not taken</div>', unsafe_allow_html=True)
    with right.container(key="score_right"):
        st.write("A 10-question survey from the US Consumer Financial Protection Bureau. It measures how secure and in "
                 "control you **feel** about money, so it comes from your answers, not from your saved numbers. The CFPB "
                 "publishes no good-or-bad cut-offs: use it to track your own change over time.")
        st.markdown(f"[About the scale and its scoring]({VS.CFPB_SOURCE})")
    with st.expander("Retake the questionnaire" if latest else "Take the questionnaire", expanded=latest is None):
        with st.form(f"cfpb_form_{pid}_{state.data_version()}"):
            picks = []
            for i, (statement, labels, _) in enumerate(VS.CFPB_ITEMS):
                picks.append(st.radio(f"{i + 1}. {statement}", labels, index=None, horizontal=True, key=f"cfpb_{i}_{state.data_version()}"))
            submitted = st.form_submit_button("Get my score", type="primary")
        if submitted:
            if any(p is None for p in picks):
                st.error("Answer every question to get a score.")
            else:
                choices = [VS.CFPB_ITEMS[i][1].index(p) for i, p in enumerate(picks)]
                try:
                    with session_scope() as db:
                        scoring.save_wellbeing(db, uid, choices)
                except RepositoryError as exc:
                    st.error(str(exc))
                else:
                    state.flash("success", "Your well-being score was saved.")
                    state.bump_data_version()
                    st.rerun()
        st.caption("Your answers are saved to your account so you can see change over time. Delete your account to remove them.")
    history_chart(history, False, "Well-being scores only. The CFPB sets no cut-offs.")


scores = data["scores"]
with session_scope() as db:                  # read fresh: the cached data must never pin an old choice
    scores = {**scores, "preferred": scoring.get_preferred(db, uid)}
st.radio("Score method", METHOD_IDS, index=METHOD_IDS.index(scores["preferred"]), format_func=METHOD_LABELS.get,
         horizontal=True, key=f"score_method_{pid}",
         help=tips.tip("financial_health_score", "The Benchmark scorecard compares simple ratios with published targets. Well-Being is a short survey about how you feel "
                                                 "about money. Pick the score to show first. Each method keeps its own history."))
method = st.session_state[f"score_method_{pid}"]
if method != scores["preferred"]:
    with session_scope() as db:
        scoring.set_preferred(db, uid, method)
    state.bump_data_version()
    st.rerun()
if method != "salarystrat":
    benchmark_panel(scores) if method == "benchmark" else cfpb_panel(scores)
    st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)
    comparison_section(scores["comparison"])
    st.caption("SalaryStrat provides general educational information, not financial, tax or legal advice.")
    st.stop()

left, right = st.columns([1, 2.6], gap="large")
with left.container(key="score_left"):
    st.markdown(f'<div class="ss-score-label">Financial Health Score {theme.tip_icon(tips.plain("financial_health_score"))}</div>'
                f'<div class="ss-score-value">{result["composite_score"]:.1f}/100</div>'
                f'{theme.plain_bar(result["composite_score"])}'
                f'<span class="ss-grade">{theme.esc(result["grade"])}</span>', unsafe_allow_html=True)
    if st.button("Re-run analysis \u27f3", width="stretch"):
        with session_scope() as db:
            svc.run_analysis(db, uid, pid, force=True)
        state.bump_data_version()
        st.rerun()
    st.markdown(f'<div class="ss-risk-label">Biggest Risk: {theme.tip_icon(tips.plain("points_lost"))}</div><div class="ss-risk-value">'
                f'{theme.esc(category_display(result["primary_bottleneck"]))}</div>', unsafe_allow_html=True)
with right.container(key="score_right"):
    st.markdown('<div class="ss-score-label" style="margin-bottom:.7rem">Score Breakdown</div>', unsafe_allow_html=True)
    rows = []
    for key in SUB_ORDER:
        label = CATEGORY_LABELS[key]
        if key in result["sub_scores"]:
            score = result["sub_scores"][key]
            rows.append(theme.bar(score, label, f"{score:.0f}/100 \u00b7 costs {result['points_lost'].get(key, 0.0):.1f} pts",
                                  tip=WHY[key].measures))
        else:
            rows.append(theme.bar(0, label, f"not scored: {result['unscored'].get(key, 'not enough data')}", empty=True, tip=WHY[key].measures))
    st.markdown("".join(rows), unsafe_allow_html=True)
    with st.expander("Why these scores? What each one means"):
        tips.why_box("composite")
        for key in SUB_ORDER:
            st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)
            tips.why_box(key)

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
             f"**{money(plan.get('total_allocated', 0), True)}** · not yet covered: **{money(plan.get('unfunded_monthly_needs', 0), True)}**")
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

comparison_section(scores["comparison"])

st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)
kelly_card.render(uid, pid)

with st.expander("How this was calculated (assumptions)"):
    for line in result["assumptions"]:
        st.write(f"• {line}")
    for note in result["notes"]:
        st.write(f"• {note}")
st.caption("SalaryStrat provides general educational information, not financial, tax or legal advice.")