"""Next Dollar: where each extra dollar should go (tax-advantaged cascade), your tax profile, and your saved links."""
import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.financial_engine import tax, tax_data
from backend.app.models import choices as C
from backend.app.repositories.errors import RepositoryError
from backend.app.services import cascade_service as cs
from backend.app.services import link_service as links
from frontend import agent_panel, state, theme, tips
from frontend.formatting import money, pct

uid = state.require_user()
pid = state.active_portfolio_id()
agent_panel.mount("cascade")
version = state.data_version()

STEP_TERM = {"match": "employer_match", "debt": "high_interest_debt", "hsa": "hsa", "roth_ira": "roth_traditional",
             "backdoor_roth": "backdoor_roth", "k401": "workplace_plan"}
STATUS_LABEL = {"funded": "Full", "partial": "Partly funded", "skipped": "Nothing left for this yet",
                "not_eligible": "Not available to you yet"}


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


@st.cache_data(ttl=300, show_spinner=False)
def load(user_id: int, portfolio_id: int, version_key: int, monthly: float | None):
    """The cascade view plus the user's links, cached per save (version) and chosen amount."""
    with session_scope() as db:
        return cs.get_cascade(db, user_id, portfolio_id, monthly), links.list_links(db, user_id)


def step_card(step, saved_links) -> None:
    title = step.title if step.owner == "Household" else f"{step.title} · {step.owner}"
    with st.container(border=True):
        left, right = st.columns([3, 1])
        mark = f" {theme.tip_icon(tips.plain(STEP_TERM[step.key]))}" if step.key in STEP_TERM else ""
        left.markdown(f"**{theme.esc(title)}**{mark}", unsafe_allow_html=True)
        right.markdown(f"<div style='text-align:right'>{theme.esc(money(step.monthly, True))} / month</div>", unsafe_allow_html=True)
        if step.annual_limit:
            used = min(100.0, step.annual / step.annual_limit * 100) if step.annual_limit else 0
            st.markdown(theme.bar(used, f"{money(step.annual)} of {money(step.annual_limit)} a year",
                                  STATUS_LABEL[step.status], empty=step.annual <= 0), unsafe_allow_html=True)
        else:
            st.caption(STATUS_LABEL[step.status])
        st.write(step.why)
        facts = []
        if step.employer_match_annual:
            facts.append(f"Free money from your employer: {money(step.employer_match_annual)} a year")
        if step.tax_saved_annual:
            facts.append(f"Estimated income tax saved: {money(step.tax_saved_annual)} a year")
        if step.current_monthly:
            facts.append(f"You currently put {money(step.current_monthly, True)} a month here")
        if facts:
            st.caption(" · ".join(facts))
        mine = [l for l in saved_links if l.category == step.link_category]
        if mine and step.status != "not_eligible":
            cols = st.columns(min(len(mine), 4))
            for col, link in zip(cols, mine[:4]):
                col.link_button(f"Open {link.name}", link.url, key=f"open_{step.key}_{step.owner}_{link.id}")


def plan_tab(view, saved_links) -> None:
    if view.result is None:
        st.info(view.problem)
        return
    result = view.result
    amount = st.number_input("How much can you save each month?", min_value=0.0, max_value=1_000_000.0, step=50.0,
                             value=float(view.default_monthly), key=f"cascade_amount_{pid}_{version}",
                             help=tips.tip("monthly_surplus", "Your budget suggests this amount: take-home pay minus needs and wants. Change it to see "
                                                  "how a different amount would be split."))
    if abs(amount - view.default_monthly) > 0.005:
        view, saved_links = load(uid, pid, version, float(amount))
        result = view.result
    st.caption(f"Your budget leaves {money(view.default_monthly, True)} a month for saving. Each step below fills up before the next one starts.")
    c1, c2, c3 = st.columns(3)
    c1.markdown(theme.stat("Employer match", money(result.match_annual) + "/yr", tips.plain("employer_match")), unsafe_allow_html=True)
    c2.markdown(theme.stat("Income tax saved", money(result.tax_saved_annual) + "/yr", tips.plain("pre_tax_contribution")), unsafe_allow_html=True)
    c3.markdown(theme.stat("Tax bracket", pct(result.marginal_rate, 0), tips.plain("marginal_rate")), unsafe_allow_html=True)
    st.markdown('<hr class="ss-rule-thin">', unsafe_allow_html=True)
    for step in result.steps:
        step_card(step, saved_links)
    with st.expander("What this assumes"):
        for note in view.notes:
            st.write(f"• {note}")
        d = tax.year_data(result.tax_year)
        st.write(f"**{result.tax_year} figures** (checked {d['verified']}):")
        names = {"brackets_and_standard_deduction": "Tax brackets and standard deduction", "retirement_limits": "401(k) and IRA limits",
                 "hsa": "HSA limits", "social_security_wage_base": "Social Security wage base"}
        for key, url in d["sources"].items():
            st.markdown(f"- [{names[key]}]({url})")


def profile_tab(view) -> None:
    prof = view.profile
    st.caption("Leave a box empty to use what's already in your plan. Nothing here changes your score.")
    years = tax.available_years()
    year_labels = ["Current year (automatic)"] + [str(y) for y in years]
    hsa_ids = [k for k, _ in C.HSA_COVERAGE_CHOICES]
    plan_options = ["Use my plan data", "Yes", "No"]
    with st.form(f"tax_profile_{pid}_{version}"):
        a, b, c = st.columns(3)
        year_pick = a.selectbox("Tax year", year_labels, index=0 if prof.tax_year_setting is None else
                                year_labels.index(str(prof.tax_year_setting)) if str(prof.tax_year_setting) in year_labels else 0)
        state_pct = b.number_input("State income tax rate (%)", min_value=0.0, max_value=20.0, step=0.5,
                                   value=round(prof.state_rate * 100, 2), help="One flat percentage for your state's income tax. Use 0 if your state has none.")
        hsa = c.selectbox("Health plan", hsa_ids, index=hsa_ids.index(prof.hsa_coverage), format_func=dict(C.HSA_COVERAGE_CHOICES).get,
                          help=tips.tip("hsa", "Pick the kind of high-deductible plan you have, or None."))
        fields = {}
        for e in prof.earners:
            st.markdown(f"**{theme.esc(e.name)}**")
            cols = st.columns(5)
            i = e.position
            age = cols[0].number_input("Age", min_value=14, max_value=120, step=1, value=e.age if "age" not in e.auto else None,
                                       placeholder=str(e.age) if e.age else "", key=f"tp_age_{i}_{version}")
            plan_choice = cols[1].selectbox("Workplace plan", plan_options, key=f"tp_plan_{i}_{version}",
                                            index=0 if "has_plan" in e.auto else (1 if e.has_plan else 2),
                                            help=tips.tip("workplace_plan"))
            rate = cols[2].number_input("Match: cents per $1", min_value=0.0, max_value=500.0, step=5.0,
                                        value=None if "match_rate" in e.auto else round(e.match_rate * 100, 2),
                                        placeholder=f"{e.match_rate * 100:.0f}", key=f"tp_rate_{i}_{version}",
                                        help=tips.tip("employer_match", "50 means the employer adds 50 cents for every dollar you put in."))
            cap = cols[3].number_input("Match up to (% of pay)", min_value=0.0, max_value=100.0, step=0.5,
                                       value=None if "match_cap" in e.auto else round(e.match_cap * 100, 2),
                                       placeholder=f"{e.match_cap * 100:.1f}", key=f"tp_cap_{i}_{version}", help=tips.tip("match_limit"))
            deferral = cols[4].number_input("You contribute now ($/mo)", min_value=0.0, step=25.0,
                                            value=None if "deferral" in e.auto else e.deferral_monthly,
                                            placeholder=f"{e.deferral_monthly:.0f}", key=f"tp_def_{i}_{version}",
                                            help=tips.tip("pre_tax_contribution", "How much you put into your workplace plan each month."))
            fields.update({f"age_{i}": None if age is None else int(age),
                           f"has_plan_{i}": {"Use my plan data": None, "Yes": True, "No": False}[plan_choice],
                           f"match_rate_{i}": None if rate is None else rate / 100,
                           f"match_cap_{i}": None if cap is None else cap / 100,
                           f"deferral_{i}": deferral})
        saved = st.form_submit_button("Save tax profile", type="primary")
    if saved:
        payload = dict(fields, tax_year=None if year_pick == year_labels[0] else int(year_pick),
                       state_tax_rate=state_pct / 100, hsa_coverage=hsa)
        run(lambda db: cs.save_profile(db, uid, pid, **payload) or "Tax profile saved.")
    st.caption(f"Filing status: **{tax_data.FILING_LABELS[view.status]}**"
               + (" (two incomes are treated as a married couple filing jointly)" if view.status == "married_joint" else "")
               + f" · Tax year used: **{prof.year}**")


def links_tab(saved_links) -> None:
    st.caption("Keep the sites where your accounts live in one place: name each link and open it in a new tab. "
               "SalaryStrat only stores the address. **Never save passwords or account numbers here.**")
    cat_ids = [k for k, _ in C.LINK_CATEGORY_CHOICES]
    labels = dict(C.LINK_CATEGORY_CHOICES)
    with st.form(f"add_link_{version}", clear_on_submit=True):
        a, b = st.columns(2)
        name = a.text_input("Name", max_chars=80, placeholder="Fidelity 401(k)")
        url = b.text_input("Web address", max_chars=2048, placeholder="https://www.fidelity.com")
        c, d = st.columns(2)
        category = c.selectbox("Type", cat_ids, index=cat_ids.index("other"), format_func=labels.get)
        notes = d.text_input("Note (optional)", max_chars=300)
        added = st.form_submit_button("Save link", type="primary")
    if added:
        run(lambda db: links.add_link(db, uid, name=name, url=url, category=category, notes=notes) and "Link saved.")
    if not saved_links:
        st.info("No links yet. Add the sites for your brokerage, 401(k), bank, CDs and loans so they're one click away.")
        return
    for cat, items in links.by_category(saved_links).items():
        st.markdown(f"**{theme.esc(labels.get(cat, 'Other'))}**")
        for link in items:
            with st.container(border=True):
                c1, c2, c3 = st.columns([3, 2, 1])
                c1.link_button(link.name, link.url, key=f"go_{link.id}")
                c2.caption(f"{link.host}" + (f" · {link.notes}" if link.notes else ""))
                if c3.button("Remove", key=f"rm_{link.id}_{version}"):
                    run(lambda db, i=link.id: links.delete_link(db, uid, i) or "Link removed.")
                with st.expander("Edit"):
                    with st.form(f"edit_link_{link.id}_{version}"):
                        n = st.text_input("Name", value=link.name, max_chars=80, key=f"en_{link.id}_{version}")
                        u = st.text_input("Web address", value=link.url, max_chars=2048, key=f"eu_{link.id}_{version}")
                        t = st.selectbox("Type", cat_ids, index=cat_ids.index(link.category), format_func=labels.get,
                                         key=f"et_{link.id}_{version}")
                        o = st.text_input("Note", value=link.notes, max_chars=300, key=f"eo_{link.id}_{version}")
                        ok = st.form_submit_button("Save changes")
                    if ok:
                        run(lambda db, i=link.id: links.update_link(db, uid, i, name=n, url=u, category=t, notes=o) and "Link updated.")


st.title("Next Dollar")
state.show_flash()
st.caption("Where each extra dollar of savings does the most good, in order: employer match, high-interest debt, HSA, IRA, 401(k), then everything else. "
           "Hover the ? next to a step for what it means; the full list is in Learn.")
view, saved_links = load(uid, pid, version, None)
# key + on_change keep the chosen tab after a save (otherwise every save would jump back to the first tab)
tab_plan, tab_profile, tab_links = st.tabs(["Your plan", "Tax profile", "My links"], key="cascade_tab", on_change="rerun")
with tab_plan:
    plan_tab(view, saved_links)
with tab_profile:
    profile_tab(view)
with tab_links:
    links_tab(saved_links)
