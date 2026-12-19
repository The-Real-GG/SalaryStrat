"""
Translates database rows (ORM objects) into the plain dictionary the financial engine expects.

This module is PURE: it never touches the database and never calls the engine. Give it a
fully loaded Portfolio (see portfolio_repository.load_full_portfolio) and it returns data.
That keeps every business rule below easy to read and to test.

MODELLING CONVENTIONS (also shown to the user as "assumptions" with every analysis):
  1. Expenses EXCLUDE debt payments. All debt minimum payments (mortgage included) are added
     on top, matching FinancialPortfolio.monthly_surplus in classes/financial_portfolio.py.
     So "Housing" = rent, or property tax/HOA/maintenance if you own; the mortgage payment
     itself belongs under Debts.
  2. Essential expenses = the budget lines marked "need" (or, for plans with no line items, housing +
     transportation + food + utilities + insurance + healthcare), or the user's own override, + all debt
     minimum payments.
  3. Retirement accounts = 401(k), Roth 401(k), Roth IRA, Traditional IRA. HSAs are treated as
     health reserves. Taxable brokerage accounts count only toward investment allocation.
  4. Health "max out-of-pocket" is approximated by the deductible on health policies.
  5. For disability policies, `coverage_amount` is the MONTHLY benefit.
  6. Accounts with neither holdings nor an allocation can't be classified and are left out of
     the allocation analysis.
"""
from backend.app.models.types import RETIREMENT_ACCOUNT_TYPES
from backend.app.services import budget, income_service

EXPENSE_FIELDS = ("housing", "transportation", "food", "utilities", "insurance", "healthcare",
                  "education", "entertainment", "subscriptions", "other")
ESSENTIAL_FIELDS = ("housing", "transportation", "food", "utilities", "insurance", "healthcare")
RETIREMENT_TYPES = RETIREMENT_ACCOUNT_TYPES
HEALTH_RESERVE_PURPOSES = {"health", "medical", "hsa"}

# Our dropdown values -> the engine's vocabulary.
JOB_STABILITY_TO_ENGINE = {"high": "STABLE", "medium": "VARIABLE", "low": "FREELANCE"}

ASSUMPTIONS = [
    "Debt minimum payments (including your mortgage) are added on top of your listed expenses, "
    "so enter only rent, property tax, HOA or maintenance under Housing.",
    "Retirement projections use your 401(k), Roth 401(k), Roth IRA and Traditional IRA accounts; "
    "HSA balances count as health reserves.",
    "Health out-of-pocket risk is approximated by your health insurance deductible.",
    "Disability coverage amounts are read as monthly benefits.",
    "If you leave the emergency-fund target on automatic, it is sized to your income stability "
    "(6 months if stable, 7.5 if variable, 9 if self-employed).",
    "Having no health insurance policy on file is scored as uninsured.",
    "If you list your spending line by line on the Budget tab, essential expenses are the lines you marked as "
    "needs (plus debt minimums), unless you've entered a manual essential-expenses figure.",
]


def _f(value) -> float:
    return float(value or 0.0)


# ----------------------------------------------------------------------------- helpers
def total_expenses(expenses) -> float:
    return sum(_f(getattr(expenses, f)) for f in EXPENSE_FIELDS) if expenses else 0.0


def essential_expenses(expenses, items=()) -> float:
    """Manual override, else the budget lines marked "need" (Step 7), else the six essential category totals."""
    if expenses is None:
        return 0.0
    if expenses.essential_monthly is not None:
        return _f(expenses.essential_monthly)
    if items:
        return round(sum(budget.monthly_amount(i.amount, i.frequency) for i in items if i.bucket == "need"), 2)
    return sum(_f(getattr(expenses, f)) for f in ESSENTIAL_FIELDS)


def total_debt_payments(debts) -> float:
    return sum(_f(d.minimum_payment) for d in debts)


def _pre_tax_category(raw: str) -> str:
    text = (raw or "").lower()
    if "401" in text or "403" in text or "457" in text or "retire" in text:
        return "401K"
    if "hsa" in text or "health" in text:
        return "HSA"
    if "fsa" in text:
        return "FSA"
    if "pension" in text:
        return "PENSION"
    return "OTHER"


def _allocation_category(key: str) -> str:
    text = key.lower()
    if "stock" in text or "equit" in text:
        return "EQUITIES"
    if "bond" in text or "fixed" in text:
        return "FIXED_INCOME"
    if "cash" in text or "money" in text:
        return "CASH"
    return "OTHER"


def _holdings_for_engine(accounts) -> tuple[list[dict], list[str]]:
    """Real holdings where we have them; otherwise split the balance by the account's allocation."""
    holdings: list[dict] = []
    notes: list[str] = []
    for acct in accounts:
        if acct.holdings:
            for h in acct.holdings:
                if _f(h.value) > 0:
                    holdings.append({"name": h.name, "value": _f(h.value), "category": h.category,
                                     "ticker": h.ticker, "is_employer_stock": bool(h.is_employer_stock),
                                     "is_diversified": bool(h.is_diversified)})
        elif acct.allocation and _f(acct.balance) > 0:
            for key, weight in acct.allocation.items():
                value = round(_f(acct.balance) * float(weight), 2)
                if value > 0:
                    # an asset-class bucket (e.g. "us_stocks") is by nature a spread of many holdings
                    holdings.append({"name": f"{acct.name} ({key})", "value": value,
                                     "category": _allocation_category(key), "ticker": None,
                                     "is_employer_stock": False, "is_diversified": True})
        elif _f(acct.balance) > 0:
            notes.append(f"'{acct.name}' has no holdings or allocation, so it was left out of the "
                         "investment allocation analysis.")
    return holdings, notes


# ------------------------------------------------------------------------ readiness check
def readiness_problems(portfolio) -> list[dict]:
    """What is missing before an analysis can be trusted? Empty list = ready."""
    problems = []
    user = portfolio.user
    if user is None or not user.age:
        problems.append({"field": "age", "message": "Enter your age."})
    income = portfolio.income
    if income is None or _f(income.gross_monthly_income) <= 0:
        problems.append({"field": "gross_monthly_income", "message": "Enter your gross monthly income."})
    if income is None or _f(income.net_monthly_income) + _f(income.other_monthly_income) <= 0:
        problems.append({"field": "net_monthly_income", "message": "Enter your take-home (net) monthly income."})
    if total_expenses(portfolio.expenses) + total_debt_payments(portfolio.debts) <= 0:
        problems.append({"field": "expenses", "message": "Enter your monthly expenses."})
    return problems


# ----------------------------------------------------------------------------- the adapter
def portfolio_to_engine_payload(portfolio) -> tuple[dict, list[str]]:
    """Returns (payload_for_calculate_financial_health, notes_about_this_particular_portfolio)."""
    income, expenses = portfolio.income, portfolio.expenses
    debts = list(portfolio.debts)
    accounts = list(portfolio.investment_accounts)

    debt_payments = total_debt_payments(debts)
    mortgage_balance = sum(_f(d.balance) for d in debts if d.debt_type == "mortgage")
    consumer_debt = sum(_f(d.balance) for d in debts if d.debt_type != "mortgage")

    retirement_accounts = [
        {"name": a.name, "current_balance": _f(a.balance), "monthly_contribution": _f(a.monthly_contribution),
         "account_type": a.account_type, "employer_match_rate": _f(a.employer_match_rate),
         "employer_match_cap": _f(a.employer_match_cap)}
        for a in accounts if a.account_type in RETIREMENT_TYPES
    ]
    holdings, notes = _holdings_for_engine(accounts)

    health_reserves = (
        sum(_f(a.balance) for a in accounts if a.account_type == "HSA")
        + sum(_f(c.balance) for c in portfolio.cash_accounts if (c.purpose or "").lower() in HEALTH_RESERVE_PURPOSES)
    )
    policies = list(portfolio.insurance_policies)

    job_stability = ("FREELANCE" if portfolio.employment_status == "self_employed"
                     else JOB_STABILITY_TO_ENGINE.get(portfolio.job_stability, "STABLE"))

    payload = {
        "age": int(portfolio.user.age) if portfolio.user and portfolio.user.age else 30,
        "net_monthly_income": _f(income.net_monthly_income) + _f(income.other_monthly_income) if income else 0.0,
        "annual_gross_income": (_f(income.gross_monthly_income) * 12 + _f(income.annual_bonus)) if income else 0.0,
        "monthly_expenses": total_expenses(expenses) + debt_payments,
        "essential_monthly_expenses": essential_expenses(expenses, portfolio.expense_items) + debt_payments,
        "current_liquid_savings": sum(_f(c.balance) for c in portfolio.cash_accounts),
        "job_stability": job_stability,
        # None = automatic (engine sizes it to income stability); a number is the user's own choice
        "target_emergency_months": (None if portfolio.target_emergency_months is None
                                    else _f(portfolio.target_emergency_months)),
        "target_retirement_age": int(portfolio.target_retirement_age),
        "desired_annual_retirement_expenses": (_f(portfolio.desired_annual_retirement_expenses) or None),
        "risk_tolerance": portfolio.risk_tolerance.upper(),
        "num_dependents": int(portfolio.dependents),
        "consumer_debt": consumer_debt,
        "mortgage_balance": mortgage_balance,
        "education_fund_goal": sum(max(0.0, _f(g.target_amount) - _f(g.current_amount))
                                   for g in portfolio.goals if (g.category or "").lower() == "education"),
        "existing_life_coverage": sum(_f(p.coverage_amount) for p in policies if p.insurance_type == "life"),
        "existing_monthly_disability_benefit": sum(_f(p.coverage_amount) for p in policies
                                                   if p.insurance_type == "disability"),
        "has_health_coverage": any(p.insurance_type == "health" for p in policies),
        "health_max_out_of_pocket": sum(_f(p.deductible) for p in policies if p.insurance_type == "health"),
        "liquid_health_reserves": health_reserves,
        "pre_tax_contributions": [
            {"name": c.name, "amount": _f(c.monthly_amount), "category": _pre_tax_category(c.category)}
            for c in portfolio.pre_tax_contributions if _f(c.monthly_amount) > 0
        ],
        "retirement_accounts": retirement_accounts,
        "investment_holdings": holdings,
        "debts": [{"name": d.name, "balance": _f(d.balance), "apr": _f(d.apr),
                   "minimum_payment": _f(d.minimum_payment)} for d in debts],
    }
    if portfolio.earners:                       # real earners only; pre-Step-6 totals were typed by the user as take-home
        estimate = income_service.estimate_note(income_service.household_from_portfolio(portfolio))
        if estimate:
            notes.append(estimate)
    return payload, notes


# --------------------------------------------------------------------------- dashboard totals
def portfolio_overview(portfolio) -> dict:
    """Headline numbers for the dashboard, using the same definitions as FinancialPortfolio.summary()."""
    income = portfolio.income
    cash = sum(_f(c.balance) for c in portfolio.cash_accounts)
    invested = sum(_f(a.balance) for a in portfolio.investment_accounts)
    other_assets = sum(_f(a.current_value) for a in portfolio.assets)
    debt_balance = sum(_f(d.balance) for d in portfolio.debts)
    monthly_income = (_f(income.net_monthly_income) + _f(income.other_monthly_income)) if income else 0.0
    expenses = total_expenses(portfolio.expenses)
    debt_payments = total_debt_payments(portfolio.debts)
    return {
        "total_cash": round(cash, 2),
        "total_investments": round(invested, 2),
        "total_other_assets": round(other_assets, 2),
        "total_assets": round(cash + invested + other_assets, 2),
        "total_debt": round(debt_balance, 2),
        "net_worth": round(cash + invested + other_assets - debt_balance, 2),
        "monthly_income": round(monthly_income, 2),
        "monthly_expenses": round(expenses, 2),
        "monthly_debt_payments": round(debt_payments, 2),
        "monthly_surplus": round(monthly_income - expenses - debt_payments, 2),
        "monthly_investment_contributions": round(
            sum(_f(a.monthly_contribution) for a in portfolio.investment_accounts), 2),
    }