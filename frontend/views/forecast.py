"""Forecast: thousands of possible futures for your net worth (Step 12), a model of ranges and not a prediction."""
import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.financial_engine import monte_carlo as M
from backend.app.repositories.errors import RepositoryError
from backend.app.services import forecast_service as fs
from frontend import agent_panel, charts, state, theme, tips
from frontend.formatting import compact_money, money, pct

uid = state.require_user()
pid = state.active_portfolio_id()
agent_panel.mount("forecast")
version = state.data_version()


@st.cache_data(ttl=600, max_entries=8, show_spinner="Running the simulation…")
def load(user_id: int, portfolio_id: int, version_key: int) -> dict:
    with session_scope() as db:
        return fs.get_forecast(db, user_id, portfolio_id)


def run(action, success: str) -> None:
    try:
        with session_scope() as db:
            action(db)
    except RepositoryError as exc:
        st.error(str(exc))
    else:
        state.flash("success", success)
        state.bump_data_version()
        st.rerun()


def headline(data: dict, real: bool) -> None:
    inp, ret = data["inputs"], data["retirement"]
    at = M.summary_at(data["result"], inp.retirement_age, real=real)
    c1, c2, c3 = st.columns(3)
    c1.markdown(theme.stat(f"Typical net worth at {inp.retirement_age}", money(at[50]), tips.plain("median")), unsafe_allow_html=True)
    c1.caption(f"Poor case {money(at[10])} · good case {money(at[90])}")
    if ret["p_target"] is None:
        c2.markdown(theme.stat("Chance of reaching your target", "—", tips.plain("nest_egg")), unsafe_allow_html=True)
        c2.caption("No retirement spending to aim for yet.")
    else:
        c2.markdown(theme.stat("Chance of reaching your target", pct(ret["p_target"], 0), tips.plain("nest_egg")), unsafe_allow_html=True)
        c2.caption(f"Target {money(ret['target'])} in today's dollars, saved by {inp.retirement_age}.")
    if ret["p_lasts"] is None:
        c3.markdown(theme.stat(f"Chance money lasts to {inp.end_age}", "—", tips.plain("ran_out")), unsafe_allow_html=True)
        c3.caption("Needs retirement spending and a retirement age before the end age.")
    else:
        c3.markdown(theme.stat(f"Chance money lasts to {inp.end_age}", pct(ret["p_lasts"], 0), tips.plain("ran_out")), unsafe_allow_html=True)
        c3.caption("Running out in " + (f"{ret['p_ran_out']:.0%} of futures, typically around age {ret['median_ran_out_age']:.0f}."
                                        if ret["p_ran_out"] else "none of the simulated futures."))


def explorer(data: dict, real: bool) -> None:
    inp, r = data["inputs"], data["result"]
    st.subheader("Net worth at a chosen age", help=tips.tip("percentile", "Pick an age to see the range of outcomes there."))
    lo, hi = inp.age + 1, inp.end_age
    default = min(max(inp.retirement_age, lo), hi)
    age = st.slider("Age", lo, hi, default, key=f"forecast_age_{pid}", help="Pick any age from next year until the forecast ends.")
    marker_default = data["target"] if data["target"] else round(M.summary_at(r, age, real=real)[50], -3)
    amount = st.number_input("Chance of having at least (net worth)", 0.0, 1e9, float(marker_default), 10_000.0,
                             key=f"forecast_amount_{pid}_{age}_{version}", help="Type any amount to see how likely it is at this age.")
    out = fs.forecast_at_age(data, age, real=real, target=amount)
    s = out["summary"]
    st.markdown(f"**At age {age}, {pct(out['p_target'], 0)} of simulated futures have at least {money(amount)}.**")
    cols = st.columns(5)
    for col, (label, q) in zip(cols, [("Poor case (10th)", 10), ("25th", 25), ("Typical (median)", 50), ("75th", 75), ("Good case (90th)", 90)]):
        col.markdown(theme.stat(label, compact_money(s[q]), tips.plain("percentile")), unsafe_allow_html=True)
    st.altair_chart(charts.forecast_histogram(out["bars"], amount if out["bars"][0]["low"] <= amount <= out["bars"][-1]["high"] else None),
                    width="stretch", theme=None)
    st.caption("Each bar is the share of simulated futures that end in that range. The orange line is the amount typed above. "
               "The tails are trimmed (lowest and highest 1%) so the bars stay readable.")
    return age


def assumptions_form(data: dict) -> None:
    v, plan = data["values"], data["plan"]
    with st.expander("Assumptions behind this forecast", expanded=not data["ready"]):
        st.caption(tips.plain("kelly"))
        st.write("Stock numbers start from the assumptions on your Dashboard (used for the Kelly stock share, see Learn), which come from "
                 f"[{data['source'] if data['ready'] else 'Aswath Damodaran, NYU Stern, 1928-2025'}]({data['source_url'] if data['ready'] else 'https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html'}). "
                 "Bond numbers and the stock/bond correlation are computed from the same yearly table. Inflation (2.5%) and the 4% "
                 "withdrawal rule are the ones your retirement analysis already uses. Past returns do not predict future returns.")
        st.write("Our own choices, not from the source: your stock share defaults to what your holdings show (or 40/60/80% by risk "
                 "tolerance when you have none), contributions grow with inflation, and paid-off debt payments are invested.")
        with st.form(f"forecast_form_{pid}_{version}"):
            a1, a2, a3, a4 = st.columns(4)
            share = a1.number_input("Stock share of investments (%)", 0.0, 100.0, round(v["equity_share"] * 100, 1), 5.0, help=tips.tip("asset_allocation"))
            sr = a2.number_input("Stock return (%)", 0.0, 30.0, round(v["stock_return"] * 100, 2), 0.25, help=tips.tip("expected_return"))
            sv = a3.number_input("Stock volatility (%)", 0.0, 80.0, round(v["stock_volatility"] * 100, 2), 0.5, help=tips.tip("volatility"))
            infl = a4.number_input("Inflation (%)", 0.0, 15.0, round(v["inflation"] * 100, 2), 0.25, help=tips.tip("inflation"))
            b1, b2, b3, b4 = st.columns(4)
            br = b1.number_input("Bond return (%)", 0.0, 20.0, round(v["bond_return"] * 100, 2), 0.25, help=tips.tip("stocks_bonds"))
            bv = b2.number_input("Bond volatility (%)", 0.0, 50.0, round(v["bond_volatility"] * 100, 2), 0.5, help=tips.tip("volatility"))
            corr = b3.number_input("Stock/bond correlation", -1.0, 1.0, round(v["stock_bond_correlation"], 2), 0.05, help=tips.tip("correlation"))
            cash = b4.number_input("Cash interest (%)", 0.0, 20.0, round(v["cash_rate"] * 100, 2), 0.25, help=tips.tip("risk_free_rate", "Here it is what your cash earns."))
            c1, c2, c3, c4 = st.columns(4)
            contrib = c1.number_input("Saving per month, incl. employer match ($)", 0.0, 1_000_000.0, round(v["monthly_contribution"], 2), 50.0,
                                      help=tips.tip("employer_match", "Starts from what your investment accounts add each month, plus any employer match."))
            ret_age = c2.number_input("Retirement age", 0, 110, int(v["retirement_age"]), 1, help="The age when you stop saving and start spending your savings.")
            end_age = c3.number_input("Forecast to age", 1, 110, int(v["end_age"]), 1)
            other = c4.number_input("Other retirement income per year ($)", 0.0, 10_000_000.0, round(v["other_retirement_income"], 2), 1000.0,
                                    help="Social Security (the US government's retirement pension) or an employer pension, in today's dollars. The forecast does not guess these for you.")
            d1, d2 = st.columns([2, 2])
            method_labels = {"parametric": "Bell-curve model (uses the numbers above)", "history": "Replay real years (1928-2025)"}
            method = d1.selectbox("How the ups and downs are made", list(method_labels), index=list(method_labels).index(v["method"]),
                                  format_func=method_labels.get,
                                  help="Replay real years draws whole years from the actual table, so the return, volatility and "
                                       "correlation boxes are ignored. Either way it is a Monte Carlo simulation (see Learn).")
            redirect = d2.checkbox("Invest the payment of a debt once it is paid off", value=bool(v["redirect_debt_payments"]))
            s1, s2 = st.columns(2)
            saved = s1.form_submit_button("Save and re-run", type="primary")
            reset = s2.form_submit_button("Back to defaults")
        if saved or reset:
            if reset:
                run(lambda db: fs.reset_assumptions(db, uid, pid), "Forecast settings reset.")
            else:
                values = dict(equity_share=share / 100, stock_return=sr / 100, stock_volatility=sv / 100, inflation=infl / 100,
                              bond_return=br / 100, bond_volatility=bv / 100, stock_bond_correlation=float(corr), cash_rate=cash / 100,
                              monthly_contribution=float(contrib), retirement_age=int(ret_age), end_age=int(end_age),
                              other_retirement_income=float(other), method=method, redirect_debt_payments=bool(redirect))
                run(lambda db: fs.save_assumptions(db, uid, pid, **values), "Forecast settings saved.")
        if v["custom"]:
            st.caption("You are using your own value for: " + ", ".join(fs.LABELS[n] for n in v["custom"]) + ".")
        if plan.get("spending_is_default") and data["ready"]:
            st.caption(f"Retirement spending is {money(plan['retirement_spending'])} a year in today's dollars: your plan has none entered, so "
                       "this is 80% of your gross income, as in your retirement analysis. Enter your own on My Portfolio.")
        elif data["ready"]:
            st.caption(f"Retirement spending: {money(plan['retirement_spending'])} a year in today's dollars, from your plan.")


st.title("Forecast")
state.show_flash()
st.caption("A model, not a prediction: it plays out thousands of possible futures from your plan's numbers and shows the range. "
           "Educational, not financial advice.")
data = load(uid, pid, version)
if not data["ready"]:
    for problem in data["problems"]:
        st.info(problem)
    assumptions_form(data)
    st.stop()

inp = data["inputs"]
real = st.toggle("Show in today's dollars", value=True, key=f"forecast_real_{pid}",
                 help=tips.tip("real_dollars", "On shows today's dollars, off shows future dollars."))
headline(data, real)
st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)
picked = st.session_state.get(f"forecast_age_{pid}")
table = M.percentile_table(data["result"], real=real)
reference = data["reference"] if real else [float(x * d) for x, d in zip(data["reference"], data["result"].deflator)]
st.subheader("Your net worth, age by age", help=tips.tip("monte_carlo"))
zoom = st.toggle("Zoom in on the typical range", value=True, key=f"forecast_zoom_{pid}",
                 help="The good cases grow very large after decades of compounding. Zoomed in, the far top of the light band runs off the "
                      "chart so the middle of the picture stays readable. Turn off to see everything.")
st.altair_chart(charts.forecast_fan_chart(table, reference, inp.retirement_age, picked, zoom=zoom), width="stretch", theme=None)
st.caption(f"Orange: the typical (median) future. Dark band: the middle half of futures. Light band: the middle 80%. Dashed black: "
           f"a straight line if every year earned exactly the average, with no ups and downs. Move your mouse over the chart for the numbers at any "
           f"age; click to hold them in place, click again to let go. {inp.paths:,} simulated futures.")
explorer(data, real)
st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)
assumptions_form(data)
with st.expander("What this leaves out"):
    for line in ["Taxes: balances are before tax, and withdrawals are not reduced for tax.",
                 "Social Security and pensions, unless you enter them as other retirement income.",
                 "Inflation is one steady rate, not a random one. Your income, spending and saving do not change except as set above.",
                 "Your home and other assets grow with inflation only; debts follow their listed rate and payment.",
                 "Fees, job loss, big purchases and market crashes beyond what the return numbers contain.",
                 "The typical future sits below the 'no ups and downs' line because big losses hurt more than equal gains help."]:
        st.write(f"• {line}")
