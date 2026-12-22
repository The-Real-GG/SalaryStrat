"""My Portfolio: everything the analysis is built from. Every save goes through the repositories/services."""
import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.models import choices as C
from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories import user_repository as users
from backend.app.repositories.errors import RepositoryError
from backend.app.services import budget, budget_service, income_service
from backend.app.services import salary
from backend.app.services.portfolio_service import SyncError, SyncResult, sync_holdings, sync_items
from frontend import agent_panel, state, tables, theme, tips
from frontend.formatting import money, pct
from frontend.tables import Col

uid = state.require_user()
pid = state.active_portfolio_id()
agent_panel.mount("portfolio")
version = state.data_version()

EMPLOYMENT = dict(C.EMPLOYMENT_CHOICES)
STABILITY = dict(C.STABILITY_CHOICES)
RISK = dict(C.RISK_CHOICES)
HOUSEHOLD = dict(C.HOUSEHOLD_CHOICES)
PAY_BASIS = dict(C.PAY_BASIS_CHOICES)

EXPENSE_COLS = [
    Col("name", "What it's for", "text"),
    Col("category", "Category", "select", C.EXPENSE_CATEGORY_CHOICES,
        help="Housing means rent, or property tax, homeowners association (HOA) fees and upkeep if you own your home. Your mortgage goes on the Debts tab."),
    Col("bucket", "Need or want", "select", C.BUDGET_BUCKET_CHOICES,
        help=tips.tip("needs_wants")),
    Col("kind", "Fixed or flexible", "select", C.EXPENSE_KIND_CHOICES,
        help=tips.tip("fixed_flexible")),
    Col("amount", "Amount", "money"),
    Col("frequency", "How often", "select", C.EXPENSE_FREQUENCY_CHOICES, help="Yearly and quarterly bills are converted to a monthly cost."),
]
CASH_COLS = [
    Col("name", "Account name", "text"),
    Col("account_type", "Type", "select", C.CASH_ACCOUNT_CHOICES, help=tips.tip("cash_accounts")),
    Col("balance", "Balance", "money"),
    Col("interest_rate", "Interest rate (APY %)", "percent", help=tips.tip("apy")),
    Col("monthly_contribution", "Monthly deposit", "money"),
    Col("purpose", "Purpose", "select", C.CASH_PURPOSE_CHOICES, help="Pick 'Health / medical costs' for money set aside for medical bills. 'Emergency fund' counts toward your emergency savings score."),
]
DEBT_COLS = [
    Col("name", "Debt name", "text"),
    Col("debt_type", "Type", "select", C.DEBT_CHOICES),
    Col("balance", "Balance owed", "money"),
    Col("apr", "APR %", "percent", help=tips.tip("apr", "Example: 23.99.")),
    Col("minimum_payment", "Minimum monthly payment", "money", help=tips.tip("minimum_payment")),
    Col("remaining_term_months", "Months remaining", "int", help="Optional", optional=True),
    Col("is_variable_rate", "Variable rate", "bool", help=tips.tip("variable_rate")),
]
ACCOUNT_COLS = [
    Col("name", "Account name", "text"),
    Col("account_type", "Type", "select", C.INVESTMENT_ACCOUNT_CHOICES,
        help=tips.tip("workplace_plan", "IRAs, Roth accounts, HSAs, 529 plans and brokerage accounts are explained in Learn.")),
    Col("balance", "Balance", "money"),
    Col("monthly_contribution", "Your monthly contribution", "money"),
    Col("employer_match_rate", "Employer match %", "percent", help=tips.tip("employer_match", "Enter 50 if your employer adds 50 cents for each $1 you put in.")),
    Col("employer_match_cap", "Match limit (% of salary)", "percent", help=tips.tip("match_limit", "Enter 6 if the match covers the first 6% of your salary.")),
]
HOLDING_COLS = [
    Col("name", "Holding", "text"),
    Col("ticker", "Ticker", "text"),
    Col("value", "Value", "money"),
    Col("category", "Asset class", "select", C.HOLDING_CHOICES, help=tips.tip("stocks_bonds")),
    Col("is_diversified", "Diversified fund", "bool", help=tips.tip("fund_types", "Tick for these. Leave unticked for an individual company's stock.")),
    Col("is_employer_stock", "Employer stock", "bool", help=tips.tip("concentration")),
]
INSURANCE_COLS = [
    Col("name", "Policy name", "text"),
    Col("insurance_type", "Type", "select", C.INSURANCE_CHOICES),
    Col("coverage_amount", "Coverage ($)", "money", help=tips.tip("insurance_coverage", "Life: the death benefit. Disability: the MONTHLY benefit. Health: leave 0.")),
    Col("premium", "Premium", "money"),
    Col("premium_frequency", "Premium paid", "select", C.PREMIUM_FREQUENCY_CHOICES),
    Col("deductible", "Deductible", "money", help=tips.tip("health_insurance", "For health insurance this is used as your out-of-pocket exposure.")),
    Col("employer_provided", "Through employer", "bool"),
]
PRETAX_COLS = [
    Col("name", "Deduction", "text", help=tips.tip("pre_tax_contribution")),
    Col("monthly_amount", "Monthly amount", "money"),
    Col("category", "Category", "select", C.PRETAX_CHOICES),
]
ASSET_COLS = [
    Col("name", "Asset", "text"),
    Col("asset_type", "Type", "select", C.ASSET_CHOICES),
    Col("current_value", "Current value", "money"),
    Col("associated_debt", "Debt against it", "money", help="What you still owe on it, such as the mortgage on a home."),
]
GOAL_COLS = [
    Col("name", "Goal", "text"),
    Col("target_amount", "Target amount", "money"),
    Col("current_amount", "Saved so far", "money"),
    Col("target_date", "Target date", "date", optional=True),
    Col("priority", "Priority (1 = highest, 5 = lowest)", "int", default=3),
    Col("category", "Category", "select", C.GOAL_CHOICES, help="'Education / college' feeds your life-insurance needs."),
]


def save(action) -> None:
    """Run `action(db)`; show validation problems, or confirm and refresh on success."""
    try:
        with session_scope() as db:
            result = action(db)
    except SyncError as exc:
        st.error("Nothing was saved. Please fix the following:")
        for err in exc.errors:
            st.error(f"Row {err['row']}: {err['message']}")
    except RepositoryError as exc:
        st.error(str(exc))
    else:
        state.flash("success", result.message() if hasattr(result, "message") else "Saved.")
        state.bump_data_version()
        st.rerun()


def items_form(kind: str, cols: list[Col], caption: str, add_title: str) -> None:
    st.caption(caption)
    new = tables.add_form(cols, key=f"add_{kind}_{pid}_{version}", title=add_title)
    if new is not None:
        def _add(db):
            pr.add_item(db, uid, pid, kind, **new)
            return SyncResult(added=1)
        save(_add)
    with session_scope() as db:
        items = pr.list_items(db, uid, pid, kind)
    if not items:
        st.info("Nothing here yet. Use the \u2795 form above to add your first one.")
        return
    with st.form(f"form_{kind}_{pid}_{version}", border=False):
        rows = tables.editor(items, cols, key=f"editor_{kind}_{pid}_{version}")
        submitted = st.form_submit_button("Save changes", type="primary")
    if submitted:
        save(lambda db: sync_items(db, uid, pid, kind, rows))


# ============================================================================== page
st.title("My Portfolio")
state.show_flash()
st.caption("Everything is saved to your account. The dashboard re-scores automatically after each save.")

with session_scope() as db:
    user = users.get_user(db, uid)
    plan = pr.load_full_portfolio(db, uid, pid)
    income, expenses = plan.income, plan.expenses
    household = income_service.household_from_portfolio(plan)
    budget_view = budget_service.budget_from_portfolio(plan)
    accounts = [(a.id, a.name, a.account_type, a.allocation) for a in plan.investment_accounts]

tabs = st.tabs(["Profile & plan", "Income", "Budget", "Cash", "Debts", "Investments", "Insurance", "More"])

# ---------------------------------------------------------------------- profile & plan
with tabs[0]:
    with st.form(f"profile_{pid}_{version}"):
        st.subheader("About you")
        c1, c2 = st.columns(2)
        name = c1.text_input("Your name", value=user.name or "")
        age = c2.number_input("Age", min_value=1, max_value=120, value=int(user.age or 30))
        city = c1.text_input("City (optional)", value=user.city or "")
        state_ = c2.text_input("State (optional)", value=user.state or "")

        st.subheader("This plan")
        plan_name = st.text_input("Plan name", value=plan.name)
        c3, c4 = st.columns(2)
        employment = c3.selectbox("Employment status", list(EMPLOYMENT), format_func=EMPLOYMENT.get,
                                  index=list(EMPLOYMENT).index(plan.employment_status) if plan.employment_status in EMPLOYMENT else 0)
        stability = c4.selectbox("Income stability", list(STABILITY), format_func=STABILITY.get,
                                 index=list(STABILITY).index(plan.job_stability),
                                 help=tips.tip("emergency_fund", "Your income stability sets the target: 6 months if stable, 7.5 if variable, 9 if unstable or self-employed."))
        risk = c3.selectbox("Investing style (risk tolerance)", list(RISK), format_func=RISK.get, index=list(RISK).index(plan.risk_tolerance),
                           help=tips.tip("risk_tolerance"))
        dependents = c4.number_input("People who depend on your income", min_value=0, max_value=30, value=int(plan.dependents))
        retire_age = c3.number_input("Target retirement age", min_value=30, max_value=100, value=int(plan.target_retirement_age))
        emergency = c4.number_input("Emergency fund target (months, 0 = automatic)", min_value=0.0, max_value=60.0, step=0.5,
                                    value=float(plan.target_emergency_months or 0.0),
                                    help=tips.tip("emergency_fund", "Leave at 0 and we'll recommend a size based on your income stability."))
        desired = st.number_input("Desired retirement spending per year (0 = automatic)", min_value=0.0, step=1000.0,
                                  value=float(plan.desired_annual_retirement_expenses or 0.0),
                                  help=tips.tip("nest_egg", "Leave at 0 for automatic: 80% of your current gross income."))
        submitted = st.form_submit_button("Save profile & plan", type="primary")
    if submitted:
        def _save_profile(db):
            users.update_profile(db, uid, name=name, age=age, city=city, state=state_)
            pr.update_portfolio(db, uid, pid, name=plan_name, employment_status=employment, job_stability=stability,
                                risk_tolerance=risk, dependents=dependents, target_retirement_age=retire_age,
                                target_emergency_months=emergency or None,
                                desired_annual_retirement_expenses=desired or None)
            st.session_state["user_name"] = name or st.session_state.get("user_email")
            return "Saved."
        save(_save_profile)

    with st.expander("Manage plans"):
        st.caption("A plan is a complete set of numbers. Keep several to compare scenarios (e.g. 'Current' vs 'After raise').")
        new_name = st.text_input("New plan name", key=f"new_plan_name_{version}")
        if st.button("Create new plan"):
            def _create(db):
                created = pr.create_portfolio(db, uid, name=new_name or "New plan")
                st.session_state["_select_portfolio"] = created.id
                return "Plan created."
            save(_create)
        with session_scope() as db:
            plan_count = len(pr.list_portfolios(db, uid))
        if plan_count > 1:
            confirm = st.checkbox("I understand this permanently deletes the selected plan and everything in it")
            if st.button("Delete this plan", disabled=not confirm):
                def _delete(db):
                    pr.delete_portfolio(db, uid, pid)          # the entry point then falls back to another plan
                    return "Plan deleted."
                save(_delete)

# ------------------------------------------------------------------ income & expenses
def earner_fields(position: int, earner, who: str, whose: str) -> income_service.EarnerInput:
    """The inputs for one person. `who` = "You"/"Partner", `whose` = "Your"/"Partner's" (used in the labels)."""
    tag = f"{position}_{pid}_{version}"
    pay = st.text_input(f"{whose} pay", value=earner.pay_text if earner else "", key=f"earner_pay_{tag}",
                        placeholder="e.g. 85k, $42.50/hr, 3,500 biweekly",
                        help="Type it however you think of it: 85000, 85k, $42.50/hr, 3,500 biweekly, 7,083 a month. "
                             "Before tax, not including a bonus.")
    bases = list(PAY_BASIS)
    basis = st.selectbox("If I don't type a unit, my pay is" if position == 1 else "If no unit is typed, their pay is",
                         bases, format_func=PAY_BASIS.get, key=f"earner_basis_{tag}",
                         index=bases.index(earner.pay_basis) if earner and earner.pay_basis in bases else 0)
    bonus = st.number_input(f"{whose} annual bonus (gross)", min_value=0.0, step=500.0,
                            value=float(earner.annual_bonus) if earner else 0.0, key=f"earner_bonus_{tag}")
    take_home = st.number_input(f"{whose} take-home per month (0 = estimate it for me)", min_value=0.0, step=100.0,
                                value=float(earner.take_home_input or 0.0) if earner else 0.0, key=f"earner_net_{tag}",
                                help="What actually lands in the bank each month after tax and payroll deductions. "
                                     "Leave at 0 and we'll estimate it from the pay above.")
    with st.expander("Paid by the hour? Set the schedule"):
        hours = st.number_input("Hours per week", min_value=1.0, max_value=100.0, step=1.0,
                                value=float(earner.hours_per_week) if earner else salary.DEFAULT_HOURS_PER_WEEK,
                                key=f"earner_hours_{tag}")
        weeks = st.number_input("Weeks worked per year", min_value=1.0, max_value=52.0, step=1.0,
                                value=float(earner.weeks_per_year) if earner else salary.DEFAULT_WEEKS_PER_YEAR,
                                key=f"earner_weeks_{tag}", help="52 if you work all year; fewer if you take unpaid time off.")
    label = ""
    if position == 2:                      # last, so both people's fields line up row for row
        label = st.text_input("Partner's name (optional)", value=earner.label if earner else "", key=f"earner_label_{tag}",
                              help="Shown instead of 'Partner' in the summary below.")
    return income_service.EarnerInput(pay_text=pay, default_basis=basis, label=label, hours_per_week=hours,
                                      weeks_per_year=weeks, annual_bonus=bonus, take_home_monthly=take_home or None)


def income_summary(h: income_service.HouseholdIncome) -> None:
    """What the app understood from the saved pay, so people can check it at a glance."""
    if not h.earners:
        return
    st.markdown("**What we understood**" + ("  \n*(from your earlier entries)*" if h.from_legacy_totals else ""))
    cols = st.columns(len(h.earners) + (1 if len(h.earners) > 1 else 0))
    for col, e in zip(cols, h.earners):
        with col:
            st.caption(e.display_name)
            st.metric("Gross per year", money(e.annual_gross_with_bonus), help=tips.tip("gross_income", "Base pay plus bonus."))
            st.metric("Take-home per month", money(e.take_home_monthly) + (" (est.)" if e.take_home_estimated else ""), help=tips.tip("take_home_pay"))
    if len(h.earners) > 1:
        with cols[-1]:
            st.caption("Household")
            st.metric("Gross per year", money(h.annual_gross))
            st.metric("Take-home per month", money(h.monthly_take_home), help=tips.tip("take_home_pay"))
        low = min(h.earners, key=lambda e: e.annual_gross_with_bonus)
        st.caption(f"{low.display_name} brings in {pct(h.share(low), 0)} of the household's gross income.")
    if h.uses_estimate:
        st.caption("Take-home marked (est.) is estimated from pay using average tax rates. Enter your real take-home "
                   "pay for a more accurate score.")


with tabs[1]:
    st.subheader("Household income")
    htype = st.radio("Who earns income in this plan?", list(HOUSEHOLD), format_func=HOUSEHOLD.get, horizontal=True,
                     index=list(HOUSEHOLD).index(household.household_type if household.household_type in HOUSEHOLD else "single"),
                     key=f"household_type_{pid}_{version}")
    with st.form(f"income_{pid}_{version}"):
        by_pos = {e.position: e for e in household.earners}
        if htype == "dual":
            left, right = st.columns(2)
            with left:
                st.markdown("**You**")
                inputs = [earner_fields(1, by_pos.get(1), "You", "Your")]
            with right:
                st.markdown("**Your partner**")
                inputs.append(earner_fields(2, by_pos.get(2), "Partner", "Partner's"))
        else:
            inputs = [earner_fields(1, by_pos.get(1), "You", "Your")]
        other = st.number_input("Other monthly income (take-home)", min_value=0.0, step=50.0,
                                value=float(income.other_monthly_income), key=f"other_income_{pid}_{version}",
                                help="Rental income, side gigs, child support, a pension: anything regular that isn't one of the jobs above.")

        income_saved = st.form_submit_button("Save income", type="primary")
    if income_saved:
        def _save_money(db):
            return income_service.save_household(db, uid, pid, household_type=htype, earners=inputs,
                                                 other_monthly_income=other)
        save(_save_money)
    income_summary(household)

# ---------------------------------------------------------------------------- budget
def budget_summary(view: budget_service.BudgetView) -> None:
    s = view.summary
    if not s.has_income:
        st.info("Add your income on the Income tab to compare your spending with your targets.")
    top = st.columns(4)
    top[0].metric("Take-home per month", money(s.take_home) + (" (est.)" if view.take_home_estimated else ""), help=tips.tip("take_home_pay"))
    top[1].metric("Needs", money(s.needs), help=tips.tip("needs_wants", "Needs here also include your minimum debt payments."))
    top[2].metric("Wants", money(s.wants), help=tips.tip("needs_wants"))
    top[3].metric("Left to save", money(s.leftover),
                  help=tips.tip("monthly_surplus", "It can go to savings, extra debt payments, or stay unassigned."))
    rows = []
    for b in s.buckets:
        if b.share is None:
            rows.append(theme.bar(0, b.label, f"{money(b.amount)} \u00b7 target {pct(b.target_share, 0)}", empty=True))
        else:
            rows.append(theme.bar(min(b.share * 100, 100), b.label,
                                  f"{money(b.amount)} \u00b7 {pct(b.share, 0)} of take-home \u00b7 target {pct(b.target_share, 0)}"))
    st.markdown("".join(rows), unsafe_allow_html=True)
    for line in budget.observations(s):
        st.markdown(f"- {line}")
    notes = list(view.notes)
    if s.debt_minimums:
        notes.append(f"Debt minimum payments from the Debts tab ({money(s.debt_minimums)} a month) are counted as needs.")
    if view.take_home_estimated:
        notes.append("Take-home pay is estimated from your salary. Enter your real take-home on the Income tab for exact numbers.")
    for note in notes:
        st.caption(note)


with tabs[2]:
    st.subheader("Your budget")
    st.caption("List your regular spending. Do NOT include loan or credit-card payments: enter those on the Debts tab "
               "and they are added automatically. Everything on the Dashboard and in your score uses this list.")
    budget_summary(budget_view)

    with st.expander("Your target split"):
        st.caption("How you'd like to divide your take-home pay. The popular starting point is 50% needs, 30% wants, "
                   "20% savings. The three must add up to 100%.")
        t = budget_view.summary.targets
        with st.form(f"targets_{pid}_{version}", border=False):
            cols3 = st.columns(3)
            n_pct = cols3[0].number_input("Needs target (%)", min_value=0.0, max_value=100.0, step=1.0,
                                          value=round(t.needs * 100, 1), key=f"t_needs_{pid}_{version}")
            w_pct = cols3[1].number_input("Wants target (%)", min_value=0.0, max_value=100.0, step=1.0,
                                          value=round(t.wants * 100, 1), key=f"t_wants_{pid}_{version}")
            s_pct = cols3[2].number_input("Savings target (%)", min_value=0.0, max_value=100.0, step=1.0,
                                          value=round(t.savings * 100, 1), key=f"t_savings_{pid}_{version}")
            buttons = st.columns([1, 1, 3])
            targets_saved = buttons[0].form_submit_button("Save targets", type="primary")
            targets_reset = buttons[1].form_submit_button("Reset to 50/30/20")
        if targets_saved:
            save(lambda db: budget_service.save_targets(db, uid, pid, needs_pct=n_pct, wants_pct=w_pct, savings_pct=s_pct))
        if targets_reset:
            save(lambda db: budget_service.save_targets(db, uid, pid, needs_pct=50, wants_pct=30, savings_pct=20))

    st.markdown("##### Your expenses")
    if budget_view.from_legacy_totals:
        st.caption("These lines were built from the category totals you entered before. Press Save changes to keep "
                   "them as individual lines you can edit.")
    new_expense = tables.add_form(EXPENSE_COLS, key=f"add_expense_item_{pid}_{version}", title="Add an expense",
                                  button="Add expense")
    if new_expense is not None:
        save(lambda db: budget_service.add_expense_item(db, uid, pid, **new_expense))
    if not budget_view.items:
        st.info("Nothing here yet. Use the \u2795 form above to add your first expense: rent, groceries, insurance, subscriptions...")
    else:
        with st.form(f"form_expense_item_{pid}_{version}", border=False):
            expense_rows = tables.editor(budget_view.items, EXPENSE_COLS, key=f"editor_expense_item_{pid}_{version}")
            expenses_saved = st.form_submit_button("Save changes", type="primary")
        if expenses_saved:
            save(lambda db: budget_service.sync_expense_items(db, uid, pid, expense_rows))

    with st.expander("Advanced: set essential expenses by hand"):
        with st.form(f"essential_{pid}_{version}", border=False):
            essential = st.number_input("Essential expenses override (0 = calculate automatically)", min_value=0.0, step=50.0,
                                        value=float(expenses.essential_monthly or 0.0), key=f"essential_{pid}_{version}_value",
                                        help="Only fill this in if you want to say exactly how much of your spending is unavoidable. "
                                             "It replaces the needs total when your score is calculated.")
            override_saved = st.form_submit_button("Save", type="primary")
        if override_saved:
            def _save_override(db):
                budget_service.save_essential_override(db, uid, pid, essential)
                return "Saved."
            save(_save_override)

# ------------------------------------------------------------------------------ cash
with tabs[3]:
    items_form("cash_account", CASH_COLS, "Checking, savings, money-market and CD accounts. Change any cell below and press Save; "
               "tick Remove to delete a row.", "Add a cash account")

# ----------------------------------------------------------------------------- debts
with tabs[4]:
    items_form("debt", DEBT_COLS, "Every loan and credit card, including your mortgage. Enter interest rates as percents (23.99, not 0.2399).",
               "Add a debt")

# ----------------------------------------------------------------------- investments
with tabs[5]:
    st.subheader("Accounts", help=tips.tip("hsa", "Brokerage accounts are explained under Taxable account in Learn."))
    items_form("investment_account", ACCOUNT_COLS, "401(k), IRAs, HSA and brokerage accounts. HSAs count as health reserves; "
               "401(k)s and IRAs drive your retirement projection.", "Add an investment account")
    if not accounts:
        st.info("Add an account above, then come back here to list what's inside it.")
    else:
        st.subheader("What's inside an account")
        chosen = st.selectbox("Account", [a[0] for a in accounts], format_func=lambda i: next(a[1] for a in accounts if a[0] == i),
                              key=f"holding_account_{pid}")
        with session_scope() as db:
            holdings = pr.list_holdings(db, uid, chosen)
        st.caption("List the funds or stocks in this account. This drives the allocation and concentration analysis.")
        new_holding = tables.add_form(HOLDING_COLS, key=f"add_holding_{chosen}_{version}", title="Add a holding")
        if new_holding is not None:
            def _add_holding(db):
                pr.add_holding(db, uid, chosen, **new_holding)
                return SyncResult(added=1)
            save(_add_holding)
        if holdings:
            with st.form(f"holdings_{chosen}_{version}", border=False):
                hrows = tables.editor(holdings, HOLDING_COLS, key=f"editor_holdings_{chosen}_{version}")
                h_saved = st.form_submit_button("Save holdings", type="primary")
            if h_saved:
                save(lambda db: sync_holdings(db, uid, chosen, hrows))
        else:
            st.info("No holdings listed for this account yet.")

        with st.expander("Don't know the exact holdings? Enter a rough split instead"):
            current = next(a[3] for a in accounts if a[0] == chosen) or {}
            with st.form(f"alloc_{chosen}_{version}"):
                cols = st.columns(4)
                split = {key: cols[i].number_input(f"{label} %", min_value=0.0, max_value=100.0, step=5.0,
                                                    value=round(float(current.get(key, 0.0)) * 100, 1), key=f"alloc_{key}_{chosen}_{version}")
                         for i, (key, label) in enumerate([("stocks", "Stocks"), ("bonds", "Bonds"), ("cash", "Cash"), ("other", "Other")])}
                a_saved = st.form_submit_button("Save split")
            if a_saved:
                def _save_alloc(db):
                    total = sum(split.values())
                    pr.update_item(db, uid, "investment_account", chosen,
                                   allocation={k: v / 100 for k, v in split.items() if v > 0} if total else None)
                    return "Saved."
                save(_save_alloc)
            st.caption("The split is only used when an account has no holdings listed. It must add up to 100%.")

# -------------------------------------------------------------------------- insurance
with tabs[6]:
    items_form("insurance_policy", INSURANCE_COLS,
               "Life, disability and health policies. If you have no health policy listed you are scored as uninsured.",
               "Add an insurance policy")

# ----------------------------------------------------------------------------- more
with tabs[7]:
    st.subheader("Pre-tax payroll deductions", help=tips.tip("pre_tax_contribution", "Examples: 401(k), HSA and FSA contributions."))
    items_form("pre_tax_contribution", PRETAX_COLS, "Amounts taken from your paycheck before tax (401k, HSA, FSA…). They count as savings.",
               "Add a payroll deduction")
    st.subheader("Assets")
    items_form("asset", ASSET_COLS, "Your home, vehicles and other property.", "Add an asset")
    st.subheader("Goals")
    items_form("goal", GOAL_COLS, "Things you're saving for.", "Add a goal")