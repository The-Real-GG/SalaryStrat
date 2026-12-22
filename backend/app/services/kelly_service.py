"""Kelly suggestion for a plan (Step 10): sourced defaults, the person's own overrides, the result, a sensitivity table,
and a recommendation in the usual shape. It informs only: it is not added to the scored recommendation waterfall, so
no SalaryStrat score or existing recommendation changes."""
from sqlalchemy.orm import Session

from backend.app.financial_engine import kelly as K
from backend.app.repositories import portfolio_repository as portfolios
from backend.app.repositories.errors import ValidationError
from backend.app.services import engine_adapter

FIELDS = ("equity_return", "equity_volatility", "risk_free_rate")


def _f(x) -> float:
    return float(x or 0.0)


def effective_assumptions(row) -> dict:
    """Defaults with the person's overrides applied. `custom` lists the fields they changed."""
    out, custom = dict(K.DEFAULTS), []
    if row is not None:
        for name in FIELDS:
            value = getattr(row, name)
            if value is not None:
                out[name] = float(value)
                custom.append(name)
    return {**out, "custom": custom}


def get_assumptions(db: Session, user_id: int, portfolio_id: int) -> dict:
    return effective_assumptions(portfolios.get_kelly_assumptions(db, user_id, portfolio_id))


def save_assumptions(db: Session, user_id: int, portfolio_id: int, *, equity_return: float, equity_volatility: float,
                     risk_free_rate: float) -> None:
    """Store the person's numbers. A value equal to the default is stored as 'use the default'."""
    values = {"equity_return": equity_return, "equity_volatility": equity_volatility, "risk_free_rate": risk_free_rate}
    for name, value in values.items():
        lo, hi = K.LIMITS[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or not lo <= value <= hi:
            raise ValidationError(f"{name.replace('_', ' ').capitalize()} must be between {lo:.0%} and {hi:.0%}.")
    portfolios.upsert_kelly_assumptions(db, user_id, portfolio_id,
                                        **{n: (None if abs(v - K.DEFAULTS[n]) < 1e-9 else v) for n, v in values.items()})


def reset_assumptions(db: Session, user_id: int, portfolio_id: int) -> None:
    portfolios.delete_kelly_assumptions(db, user_id, portfolio_id)


def equity_share(holdings: list[dict]) -> float | None:
    """Share of invested money in stocks, or None when there are no holdings to look at."""
    total = sum(_f(h.get("value")) for h in holdings)
    if total <= 0:
        return None
    return round(sum(_f(h.get("value")) for h in holdings if str(h.get("category", "")).upper() == "EQUITIES") / total, 4)


def kelly_from_portfolio(plan, assumptions: dict | None = None) -> dict:
    a = assumptions or effective_assumptions(plan.kelly_assumptions)
    payload, _ = engine_adapter.portfolio_to_engine_payload(plan)
    age = int(plan.user.age) if plan.user is not None and plan.user.age else None
    years = None if age is None else max(0, int(plan.target_retirement_age) - age)
    risk = (plan.risk_tolerance or "moderate").lower()
    current = equity_share(payload["investment_holdings"])
    result = K.suggest(a["equity_return"], a["risk_free_rate"], a["equity_volatility"], risk, years)
    return {
        "assumptions": a, "risk_tolerance": risk, "years_to_goal": years, "result": result.__dict__,
        "current_equity": current, "sensitivity": K.sensitivity(a["equity_return"], a["risk_free_rate"], a["equity_volatility"], risk, years),
        "recommendation": K.recommendation(result, current), "example": K.example_bet(),
        "source": K.ASSUMPTION_SOURCE, "source_url": K.ASSUMPTION_URL, "source_note": K.ASSUMPTION_NOTE,
        "fractions": K.FRACTIONS, "ceilings": K.HORIZON_CEILINGS, "version": K.KELLY_VERSION,
    }


def get_kelly(db: Session, user_id: int, portfolio_id: int) -> dict:
    return kelly_from_portfolio(portfolios.load_full_portfolio(db, user_id, portfolio_id))
