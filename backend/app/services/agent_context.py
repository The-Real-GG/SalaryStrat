"""A compact, numbers-only text summary of the page the person is looking at, for the AI assistant (Step 11).

Privacy by construction: only amounts, rates, ratios, types and the app's own titles are written. Names of accounts,
debts, goals and plans, notes, e-mail, address and the person's name are never read here. The text is also size-capped
because free AI tiers limit tokens per minute."""
import re
from datetime import date

from sqlalchemy.orm import Session

from backend.app.repositories import portfolio_repository as portfolios
from backend.app.repositories import roth_ira_repository as iras
from backend.app.services import analysis_service, budget_service, cascade_service, engine_adapter, ira_service, kelly_service
from backend.app.services import forecast_service, scoring_service
from backend.app.services.errors import IncompleteProfileError

MAX_CHARS = 5200          # about 1,300 tokens
PAGES = ("dashboard", "portfolio", "cascade", "forecast", "ira", "account")


def _m(x) -> str:
    return f"${float(x or 0):,.0f}"


def _p(x, places: int = 1) -> str:
    return "n/a" if x is None else f"{float(x) * 100:.{places}f}%"


def _dashboard(db: Session, uid: int, pid: int) -> list[str]:
    out = []
    ov = analysis_service.get_overview(db, uid, pid)
    out.append(f"Overview: net worth {_m(ov['net_worth'])}, assets {_m(ov['total_assets'])}, debt {_m(ov['total_debt'])}, "
               f"take-home {_m(ov['monthly_income'])}/mo, expenses {_m(ov['monthly_expenses'])}/mo, "
               f"debt payments {_m(ov['monthly_debt_payments'])}/mo, surplus {_m(ov['monthly_surplus'])}/mo.")
    try:
        res = analysis_service.run_analysis(db, uid, pid).to_dict()
    except IncompleteProfileError as exc:
        out.append("The score cannot be calculated yet. Missing: " + "; ".join(p["message"] for p in exc.problems))
        return out
    subs = ", ".join(f"{k} {v:.0f}" for k, v in res["sub_scores"].items())
    out.append(f"SalaryStrat score {res['composite_score']}/100 ({res['grade']}). Sub-scores: {subs}. "
               f"Weakest area: {res['primary_bottleneck']}.")
    out.append("Action plan (priority 1 = most urgent): " + " | ".join(
        f"P{r['priority']} {r['title']} ({_m(r['target_monthly_allocation'])}/mo, improves {r['impacted_metric']})"
        for r in res["recommendations"][:6]))
    b = budget_service.get_budget(db, uid, pid).to_dict()
    out.append(f"Budget: take-home {_m(b['take_home'])}, needs {_m(b['needs'])}, wants {_m(b['wants'])}, leftover {_m(b['leftover'])}.")
    bm = scoring_service.run_benchmark(db, uid, pid)
    if bm["score"] is None:
        out.append("Benchmark scorecard: not enough data to score.")
    else:
        out.append(f"Benchmark scorecard {bm['score']:.0f}/100 ({bm['grade']}): " + "; ".join(
            f"{r['label']}: " + (f"{r['value_text']} vs target {r['target']}" if r["score"] is not None else "not scored")
            for r in bm["ratios"]))
    pref = scoring_service.get_preferred(db, uid)
    wb = scoring_service.wellbeing_history(db, uid)
    out.append(f"Score method shown: {pref}. CFPB well-being: " + (f"latest {wb[-1]['composite_score']:.0f}/100." if wb else "not taken."))
    k = kelly_service.get_kelly(db, uid, pid)
    r, a = k["result"], k["assumptions"]
    out.append(
        f"Kelly card: expected stock return {_p(a['equity_return'], 2)}, volatility {_p(a['equity_volatility'], 2)}, risk-free "
        f"{_p(a['risk_free_rate'], 2)}" + (" (person edited: " + ", ".join(a["custom"]) + ")" if a["custom"] else " (sourced defaults)")
        + f". Risk tolerance {k['risk_tolerance']}, years to retirement target {k['years_to_goal']}. Full Kelly {r['full_kelly'] * 100:.0f}%; "
        f"uses {r['fraction'] * 100:.0f}% of it = {r['fractional'] * 100:.0f}%; limits applied: {', '.join(r['limits']) or 'none'}; "
        f"suggested stock share {r['suggested'] * 100:.0f}%. Current stock share "
        f"{'unknown (no holdings)' if k['current_equity'] is None else _p(k['current_equity'])}. "
        f"Verdict: {k['recommendation']['title']}.")
    return out


def _portfolio(db: Session, uid: int, pid: int) -> list[str]:
    plan = portfolios.load_full_portfolio(db, uid, pid)
    out = []
    ov = engine_adapter.portfolio_overview(plan)
    out.append(f"Totals: cash {_m(ov['total_cash'])}, investments {_m(ov['total_investments'])}, other assets {_m(ov['total_other_assets'])}, "
               f"debt {_m(ov['total_debt'])}, net worth {_m(ov['net_worth'])}.")
    out.append(f"Income: take-home {_m(ov['monthly_income'])}/mo. Expenses {_m(ov['monthly_expenses'])}/mo. "
               f"Debt payments {_m(ov['monthly_debt_payments'])}/mo.")
    debts = [f"{d.debt_type} {_m(d.balance)} at {_p(d.apr)}, min {_m(d.minimum_payment)}/mo" for d in plan.debts]
    out.append("Debts: " + ("; ".join(debts) if debts else "none entered."))
    accts = [f"{a.account_type} {_m(a.balance)}, adds {_m(a.monthly_contribution)}/mo" for a in plan.investment_accounts]
    out.append("Investment accounts: " + ("; ".join(accts) if accts else "none entered."))
    out.append(f"Cash accounts: {len(plan.cash_accounts)}, insurance policies: {len(plan.insurance_policies)}, goals: {len(plan.goals)}.")
    problems = engine_adapter.readiness_problems(plan)
    out.append("Missing before scoring: " + ("; ".join(p["message"] for p in problems) if problems else "nothing."))
    return out


def _cascade(db: Session, uid: int, pid: int) -> list[str]:
    v = cascade_service.get_cascade(db, uid, pid, None)
    if v.result is None:
        return [f"Next Dollar cannot run yet: {v.problem}"]
    res = v.result
    out = [f"Saving {_m(v.monthly)}/mo is being split (tax year {res.tax_year}, marginal rate {_p(res.marginal_rate)})."]
    out.append("Steps: " + " | ".join(
        f"{s.title} {_m(s.monthly)}/mo ({s.status}"
        + (f", limit {_m(s.annual_limit)}/yr" if s.annual_limit else "")
        + (f", tax saved {_m(s.tax_saved_annual)}/yr" if s.tax_saved_annual else "")
        + (f", employer match {_m(s.employer_match_annual)}/yr" if s.employer_match_annual else "") + ")" for s in res.steps))
    out.append(f"Unallocated: {_m(res.unallocated_monthly)}/mo.")
    return out


def _forecast(db: Session, uid: int, pid: int) -> list[str]:
    f = forecast_service.get_forecast(db, uid, pid)
    if not f["ready"]:
        return ["The forecast cannot run yet: " + "; ".join(f["problems"])]
    i, v, r = f["inputs"], f["values"], f["retirement"]
    out = [f"Forecast of {i.paths:,} simulated futures, age {i.age} to {i.end_age}, retirement at {i.retirement_age}, in today's dollars. "
           f"Method: {'real years 1928-2025 replayed' if i.method == 'history' else 'bell-curve model'}."]
    out.append(f"Starting point: cash {_m(i.cash)}, investments {_m(i.invested)}, other assets {_m(i.other_assets)}, debts "
               f"{_m(sum(d.balance for d in i.debts))}; saving {_m(i.monthly_contribution)}/mo including employer match; retirement spending "
               f"{_m(i.retirement_spending)}/yr, other retirement income {_m(i.other_retirement_income)}/yr.")
    out.append(f"Assumptions: stock share {_p(i.equity_share, 0)}, stocks {_p(i.stock_return, 2)} return and {_p(i.stock_volatility, 1)} volatility, "
               f"bonds {_p(i.bond_return, 2)} and {_p(i.bond_volatility, 1)}, correlation {i.stock_bond_correlation:.2f}, cash {_p(i.cash_rate, 2)}, "
               f"inflation {_p(i.inflation, 1)}" + (" (person edited: " + ", ".join(v["custom"]) + ")" if v["custom"] else " (defaults)") + ".")
    a, e = f["at_retirement"], f["at_end"]
    out.append(f"Net worth at {i.retirement_age}: poor case (10th percentile) {_m(a[10])}, 25th {_m(a[25])}, typical (median) {_m(a[50])}, "
               f"75th {_m(a[75])}, good case (90th) {_m(a[90])}. At {i.end_age}: poor {_m(e[10])}, typical {_m(e[50])}, good {_m(e[90])}.")
    if r["p_target"] is not None:
        out.append(f"Retirement target {_m(r['target'])} (spending less other income, divided by 4%): chance of having it in investments and cash "
                   f"at {i.retirement_age} is {_p(r['p_target'], 0)}.")
    if r["p_lasts"] is not None:
        out.append(f"Chance the money lasts to {i.end_age}: {_p(r['p_lasts'], 0)}; runs out in {_p(r['p_ran_out'], 0)} of futures"
                   + (f", typically around age {r['median_ran_out_age']:.0f}." if r["median_ran_out_age"] else "."))
    return out


def _ira(db: Session, uid: int, pid: int) -> list[str]:
    rows = iras.list_iras(db, uid)
    if not rows:
        return ["No IRAs are tracked yet."]
    today = date.today()
    return [f"IRA {i + 1}: {s['ira_type']}, owner age {s['owner_age']:.0f}, limit {_m(s['annual_limit'])}, contributed this year "
            f"{_m(s['ytd_contributions'])}, room left {_m(s['remaining_this_year'])}, five-year rule met: {s['five_year_rule_met']}, "
            f"balance {_m(s['total_balance'])}" for i, s in enumerate(ira_service.ira_status(r, today) for r in rows)]


def _account(db: Session, uid: int, pid: int) -> list[str]:
    return ["No financial data is shown on this page."]


BUILDERS = {"dashboard": _dashboard, "portfolio": _portfolio, "cascade": _cascade, "forecast": _forecast, "ira": _ira, "account": _account}


def build_context(db: Session, uid: int, pid: int, page: str) -> str:
    """The numbers on `page` as text. Raises KeyError for an unknown page; every query is scoped to `uid`."""
    lines = BUILDERS[page](db, uid, pid)
    text = "\n".join(lines)
    return text if len(text) <= MAX_CHARS else text[:MAX_CHARS].rsplit("\n", 1)[0] + "\n[summary shortened]"


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_LONG_DIGITS = re.compile(r"(?<![\d.,$])\d[\d\s-]{7,}\d(?![\d.,])")


def scrub(text: str) -> str:
    """Remove e-mail addresses and long digit strings (phone, card, account, SSN) from what the person typed."""
    return _LONG_DIGITS.sub("[number removed]", _EMAIL.sub("[email removed]", text))
