"""Net-worth forecast for a plan (Step 12): the plan's numbers become simulation inputs, the person's own overrides are
applied on top, and the Monte Carlo engine runs. It informs only: nothing here feeds a score or a recommendation."""
from dataclasses import replace

from sqlalchemy.orm import Session

from backend.app.financial_engine import market_data
from backend.app.financial_engine import monte_carlo as M
from backend.app.financial_engine.retirement_analysis import DEFAULT_SAFE_WITHDRAWAL_RATE
from backend.app.repositories import portfolio_repository as portfolios
from backend.app.repositories.errors import ValidationError
from backend.app.services import engine_adapter, kelly_service

# every setting the person can override, with its kind
RATE_FIELDS = ("stock_return", "stock_volatility", "bond_return", "bond_volatility", "stock_bond_correlation", "inflation",
               "cash_rate", "equity_share")
MONEY_FIELDS = ("monthly_contribution", "other_retirement_income")
INT_FIELDS = ("retirement_age", "end_age")
FIELDS = RATE_FIELDS + MONEY_FIELDS + INT_FIELDS + ("method", "redirect_debt_payments")
LABELS = {"stock_return": "stock return", "stock_volatility": "stock volatility", "bond_return": "bond return",
          "bond_volatility": "bond volatility", "stock_bond_correlation": "stock and bond correlation", "inflation": "inflation",
          "cash_rate": "cash interest", "equity_share": "stock share", "monthly_contribution": "monthly saving",
          "other_retirement_income": "other retirement income", "retirement_age": "retirement age", "end_age": "forecast end age",
          "method": "simulation method", "redirect_debt_payments": "invest paid-off debt payments"}


def _f(x) -> float:
    return float(x or 0.0)


def employer_match_monthly(payload: dict) -> float:
    """Free money from employer matches, by the same rule the retirement analysis uses."""
    gross_monthly = _f(payload.get("annual_gross_income")) / 12.0
    total = 0.0
    for acc in payload["retirement_accounts"]:
        if acc["employer_match_rate"] > 0 and acc["employer_match_cap"] > 0 and gross_monthly > 0:
            total += min(acc["monthly_contribution"], gross_monthly * acc["employer_match_cap"]) * acc["employer_match_rate"]
    return total


def plan_values(plan) -> dict:
    """What the plan itself says, before any override. `None` for age means it is not known yet."""
    payload, _ = engine_adapter.portfolio_to_engine_payload(plan)
    kelly = kelly_service.effective_assumptions(plan.kelly_assumptions)
    risk = (plan.risk_tolerance or "moderate").lower()
    current_equity = kelly_service.equity_share(payload["investment_holdings"])
    gross = _f(payload["annual_gross_income"])
    spending = _f(plan.desired_annual_retirement_expenses)
    contribution = sum(_f(a.monthly_contribution) for a in plan.investment_accounts)
    stats = market_data.statistics()
    return {
        "age": int(plan.user.age) if plan.user is not None and plan.user.age else None,
        "retirement_age": int(plan.target_retirement_age),
        "end_age": M.DEFAULT_END_AGE,
        "cash": sum(_f(c.balance) for c in plan.cash_accounts),
        "invested": sum(_f(a.balance) for a in plan.investment_accounts),
        "other_assets": sum(_f(a.current_value) for a in plan.assets),
        "debts": tuple(M.Debt(_f(d.balance), _f(d.apr), _f(d.minimum_payment)) for d in plan.debts if _f(d.balance) > 0),
        "own_contribution": contribution,
        "employer_match": employer_match_monthly(payload),
        "monthly_contribution": contribution + employer_match_monthly(payload),
        "retirement_spending": spending if spending > 0 else gross * 0.80,         # same fallback as the retirement analysis
        "spending_is_default": spending <= 0,
        "other_retirement_income": 0.0,
        "equity_share": current_equity if current_equity is not None else M.DEFAULT_EQUITY_SHARE.get(risk, 0.6),
        "equity_share_known": current_equity is not None,
        "stock_return": kelly["equity_return"], "stock_volatility": kelly["equity_volatility"], "cash_rate": kelly["risk_free_rate"],
        "bond_return": M.BOND_RETURN, "bond_volatility": M.BOND_VOLATILITY, "stock_bond_correlation": M.STOCK_BOND_CORRELATION,
        "inflation": M.DEFAULT_INFLATION, "method": "parametric", "redirect_debt_payments": True,
        "risk_tolerance": risk, "bond_source_stats": {k: stats[k] for k in ("bond_return", "bond_volatility", "stock_bond_correlation")},
    }


def effective(row, plan_vals: dict) -> dict:
    """The plan's values with the person's overrides applied. `custom` lists what they changed."""
    out, custom = {k: plan_vals[k] for k in FIELDS}, []
    if row is not None:
        for name in FIELDS:
            v = getattr(row, name)
            if v is not None:
                out[name] = v if name in ("method",) else (bool(v) if name == "redirect_debt_payments" else (int(v) if name in INT_FIELDS else float(v)))
                custom.append(name)
    return {**out, "custom": custom}


def target_nest_egg(spending: float, other_income: float = 0.0) -> float | None:
    """Today's dollars needed at retirement: yearly spending not covered by other income, divided by the 4% rule."""
    need = max(0.0, _f(spending) - _f(other_income))
    return None if need <= 0 else round(need / DEFAULT_SAFE_WITHDRAWAL_RATE, 2)


def build_inputs(plan_vals: dict, values: dict, *, paths: int = M.DEFAULT_PATHS, seed: int = M.DEFAULT_SEED) -> M.Inputs:
    return M.Inputs(
        age=plan_vals["age"], retirement_age=values["retirement_age"], end_age=values["end_age"], cash=plan_vals["cash"],
        invested=plan_vals["invested"], other_assets=plan_vals["other_assets"], debts=plan_vals["debts"],
        monthly_contribution=values["monthly_contribution"], redirect_debt_payments=values["redirect_debt_payments"],
        retirement_spending=plan_vals["retirement_spending"], other_retirement_income=values["other_retirement_income"],
        equity_share=values["equity_share"], stock_return=values["stock_return"], stock_volatility=values["stock_volatility"],
        bond_return=values["bond_return"], bond_volatility=values["bond_volatility"],
        stock_bond_correlation=values["stock_bond_correlation"], cash_rate=values["cash_rate"], inflation=values["inflation"],
        method=values["method"], paths=paths, seed=seed)


# ------------------------------------------------------------------------------------------------ saving settings
def _check(name: str, value):
    if name in RATE_FIELDS:
        lo, hi = M.LIMITS[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or not lo <= value <= hi:
            raise ValidationError(f"{LABELS[name].capitalize()} must be between {lo:.0%} and {hi:.0%}.")
    elif name in MONEY_FIELDS:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or not 0 <= value <= 10_000_000:
            raise ValidationError(f"{LABELS[name].capitalize()} must be zero or more.")
    elif name in INT_FIELDS:
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 110:
            raise ValidationError(f"{LABELS[name].capitalize()} must be a whole number of years between 0 and 110.")
    elif name == "method":
        if value not in M.METHODS:
            raise ValidationError("Unknown simulation method.")
    elif not isinstance(value, bool):
        raise ValidationError(f"{LABELS[name].capitalize()} must be yes or no.")


def get_assumptions(db: Session, user_id: int, portfolio_id: int) -> dict:
    plan = portfolios.load_full_portfolio(db, user_id, portfolio_id)
    return effective(portfolios.get_forecast_assumptions(db, user_id, portfolio_id), plan_values(plan))


def save_assumptions(db: Session, user_id: int, portfolio_id: int, **values) -> None:
    """Store the person's settings. A value equal to what the plan or the sourced default gives is stored as 'use the default'."""
    unknown = set(values) - set(FIELDS)
    if unknown:
        raise ValidationError(f"Unknown setting(s): {', '.join(sorted(unknown))}.")
    plan = portfolios.load_full_portfolio(db, user_id, portfolio_id)
    base = plan_values(plan)
    for name, value in values.items():
        _check(name, value)
    age = base["age"]
    merged = {**{k: base[k] for k in FIELDS}, **values}
    if age is not None and merged["retirement_age"] < age:
        raise ValidationError("Retirement age cannot be before your current age.")
    if merged["retirement_age"] > merged["end_age"]:
        raise ValidationError("Retirement age cannot be after the forecast end age.")
    if age is not None and merged["end_age"] <= age:
        raise ValidationError("The forecast must end after your current age.")
    same = lambda a, b: (abs(float(a) - float(b)) < 1e-9) if isinstance(a, (int, float)) and not isinstance(a, bool) else a == b  # noqa: E731
    portfolios.upsert_forecast_assumptions(db, user_id, portfolio_id,
                                           **{n: (None if same(v, base[n]) else v) for n, v in values.items()})


def reset_assumptions(db: Session, user_id: int, portfolio_id: int) -> None:
    portfolios.delete_forecast_assumptions(db, user_id, portfolio_id)


# ---------------------------------------------------------------------------------------------------- run + readouts
def run_forecast(plan, *, paths: int = M.DEFAULT_PATHS, seed: int = M.DEFAULT_SEED) -> dict:
    """Everything the page and the assistant need. `result` holds the arrays; the rest is plain numbers and text.
    When the plan is not ready (no age yet) or the settings do not make sense, `ready` is False and `problems` says why."""
    plan_vals = plan_values(plan)
    values = effective(plan.forecast_assumptions, plan_vals)
    base = {"ready": False, "problems": [], "values": values, "plan": plan_vals, "custom": values["custom"]}
    if plan_vals["age"] is None:
        return {**base, "problems": ["Enter your age (Account page) to see a forecast."]}
    if plan_vals["cash"] + plan_vals["invested"] + plan_vals["other_assets"] <= 0 and plan_vals["monthly_contribution"] <= 0:
        return {**base, "problems": ["Add some accounts or a monthly saving amount to your plan to see a forecast."]}
    try:
        inputs = build_inputs(plan_vals, values, paths=paths, seed=seed)
        result = M.simulate(inputs)
    except M.ForecastError as exc:
        return {**base, "problems": [str(exc)]}
    target = target_nest_egg(plan_vals["retirement_spending"], values["other_retirement_income"])
    return {**base, "ready": True, "result": result, "inputs": inputs, "target": target,
            "retirement": M.retirement_readout(result, target), "at_retirement": M.summary_at(result, inputs.retirement_age),
            "at_end": M.summary_at(result, inputs.end_age), "today": M.summary_at(result, inputs.age),
            "reference": M.deterministic_median_check(inputs), "ages": [int(a) for a in result.ages],
            "table": M.percentile_table(result), "source": market_data.SOURCE, "source_url": market_data.SOURCE_URL,
            "model_version": M.MODEL_VERSION}


def get_forecast(db: Session, user_id: int, portfolio_id: int, *, paths: int = M.DEFAULT_PATHS) -> dict:
    return run_forecast(portfolios.load_full_portfolio(db, user_id, portfolio_id), paths=paths)


def forecast_at_age(forecast: dict, age: int, *, real: bool = True, target: float | None = None) -> dict:
    """The spread of net worth at one age: percentile numbers, histogram bars and the chance of reaching `target`."""
    r = forecast["result"]
    out = {"summary": M.summary_at(r, age, real=real), "bars": M.histogram_at(r, age, real=real)}
    out["p_target"] = None if not target else M.probability_at_least(r, age, target, real=real)
    return out
