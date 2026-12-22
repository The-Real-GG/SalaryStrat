"""The Kelly card on the Dashboard: a read-only suggested stock share, the assumptions behind it, and how sensitive it is."""
import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.financial_engine import kelly as K
from backend.app.repositories.errors import RepositoryError
from backend.app.services import kelly_service as ks
from frontend import charts, state, theme, tips

LIMIT_TEXT = {"no_edge": "With these numbers stocks are not expected to beat the risk-free rate, so Kelly suggests none.",
              "leverage": "Kelly suggested more than 100%, which would mean borrowing to invest. We cap it at 100%.",
              "horizon": "Your goal is close, so we limit how much can sit in stocks."}


@st.cache_data(ttl=300, show_spinner=False)
def _load(user_id: int, portfolio_id: int, version_key: int) -> dict:
    with session_scope() as db:
        return ks.get_kelly(db, user_id, portfolio_id)


def render(uid: int, pid: int) -> None:
    version = state.data_version()
    data = _load(uid, pid, version)
    res, a = data["result"], data["assumptions"]
    st.subheader("Investing: how much in stocks?")
    left, right = st.columns([1, 2.6], gap="large")
    with left:
        st.markdown(f'<div class="ss-score-label">Kelly-based stock share {theme.tip_icon(tips.plain("kelly"))}</div><div class="ss-score-value">{res["suggested"]:.0%}</div>'
                    f'{theme.plain_bar(res["suggested"] * 100)}', unsafe_allow_html=True)
        cur = data["current_equity"]
        st.caption("Your current stock share: " + ("not known yet (add holdings)" if cur is None else f"{cur:.0%}"))
    with right:
        st.write(f"A {data['risk_tolerance']} investor uses {res['fraction']:.0%} of full Kelly (the Kelly criterion's growth-maximising share, see Learn). "
                 f"Full Kelly with the assumptions below is {res['full_kelly']:.0%}, so the suggestion is "
                 f"{res['fractional']:.0%} before limits.")
        for key in res["limits"]:
            st.info(LIMIT_TEXT[key])
        rec = data["recommendation"]
        st.markdown(f"**{theme.esc(rec['title'])}**", unsafe_allow_html=True)
        st.write(rec["action_description"])
    st.caption("Kelly maximises long-run growth and is aggressive, which is why a fraction of it is used. It is very sensitive "
               "to the return you assume. This is educational, not financial advice.")

    with st.expander("Assumptions behind this suggestion"):
        st.write(f"Defaults: {data['source_note']}")
        st.markdown(f"Source: [{data['source']}]({data['source_url']})")
        st.write("Our own choices, not from the source: the share of Kelly used "
                 + ", ".join(f"{k} {v:.0%}" for k, v in data["fractions"].items())
                 + "; and a ceiling on stocks when your goal is near: "
                 + ", ".join(f"{y} years or less: {c:.0%}" for y, c in data["ceilings"]) + ".")
        years = data["years_to_goal"]
        st.write("Years until your target retirement age: " + ("unknown (add your age)" if years is None else str(years)))
        with st.form(f"kelly_form_{pid}_{version}"):
            c1, c2, c3 = st.columns(3)
            ret = c1.number_input("Expected stock return (%)", 0.0, 50.0, round(a["equity_return"] * 100, 2), 0.25, key=f"kelly_ret_{pid}_{version}",
                                help=tips.tip("expected_return"))
            vol = c2.number_input("Stock volatility (%)", 2.0, 100.0, round(a["equity_volatility"] * 100, 2), 0.5, key=f"kelly_vol_{pid}_{version}",
                                help=tips.tip("volatility"))
            rf = c3.number_input("Risk-free rate (%)", 0.0, 20.0, round(a["risk_free_rate"] * 100, 2), 0.25, key=f"kelly_rf_{pid}_{version}",
                                help=tips.tip("risk_free_rate"))
            b1, b2 = st.columns(2)
            saved = b1.form_submit_button("Save assumptions", type="primary")
            reset = b2.form_submit_button("Back to sourced defaults")
        if saved or reset:
            try:
                with session_scope() as db:
                    if reset:
                        ks.reset_assumptions(db, uid, pid)
                    else:
                        ks.save_assumptions(db, uid, pid, equity_return=ret / 100, equity_volatility=vol / 100, risk_free_rate=rf / 100)
            except RepositoryError as exc:
                st.error(str(exc))
            else:
                state.flash("success", "Assumptions reset." if reset else "Assumptions saved.")
                state.bump_data_version()
                st.rerun()
        if a["custom"]:
            st.caption("You are using your own value for: " + ", ".join(n.replace("_", " ") for n in a["custom"]) + ".")

    with st.expander("What if the stock return is different?"):
        st.altair_chart(charts.kelly_sensitivity_chart(data["sensitivity"], data["current_equity"]), width="stretch", theme=None)
        st.caption("Suggested stock share if the return you assume were lower or higher, other numbers unchanged. "
                   "The dashed line is your current share.")
        lower = next(r for r in data["sensitivity"] if abs(r["shift"] + 0.01) < 1e-9)
        st.write(f"If returns are 1 percentage point lower, the suggestion becomes {lower['suggested']:.0%}.")

    with st.expander("How the Kelly criterion works"):
        ex = data["example"]
        st.write("Imagine a coin that lands heads "
                 f"{ex['win_probability']:.0%} of the time and pays even money. The Kelly bet is {ex['kelly']:.0%} of your money each "
                 "round: enough to grow fast, not so much that a losing streak wipes you out.")
        st.write("For stocks the same idea gives: share = (expected return - risk-free rate) / volatility squared. "
                 "Because that number is often above 100% with historical returns, and because real returns are uncertain, "
                 "we use only a fraction of it and never suggest borrowing.")
