"""
Kelly criterion for the stock/safe split (Step 10). Pure Python (numpy for the multi-asset case): no database, no Streamlit.

Kelly sizes a position to maximise the long-run growth rate of wealth. For one risky asset with expected return
mu, volatility sigma and a risk-free rate r, the continuous-time answer is f* = (mu - r) / sigma^2: the share of
wealth to hold in the risky asset (above 1 means borrowing to invest, which we never suggest).

Full Kelly is aggressive: it is very sensitive to the inputs and tolerates large drawdowns. So the suggestion is a
FRACTION of full Kelly (by risk tolerance), capped at 100% (no leverage) and, for short horizons, at a lower ceiling.
The horizon ceilings and the fractions are OUR choices (flagged as such in the app); the formulas are standard.

Defaults for the one risky asset we model (US large-cap stocks) and the risk-free rate come from Aswath Damodaran's
"Historical Returns on Stocks, Bonds and Bills" (NYU Stern), annual US data 1928-2025, arithmetic averages.
"""
from dataclasses import dataclass, field

KELLY_VERSION = "1"

# ----------------------------------------------------------------------------------------- defaults + sources
EQUITY_RETURN, EQUITY_VOL, RISK_FREE = 0.1185, 0.194, 0.0341
DEFAULTS = {"equity_return": EQUITY_RETURN, "equity_volatility": EQUITY_VOL, "risk_free_rate": RISK_FREE}
ASSUMPTION_SOURCE = "Aswath Damodaran, Historical Returns on Stocks, Bonds and Bills (NYU Stern), US, 1928-2025"
ASSUMPTION_URL = "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html"
ASSUMPTION_NOTE = ("S&P 500 with dividends: arithmetic average 11.85% a year, standard deviation 19.4%. "
                   "3-month Treasury bills: arithmetic average 3.41% (used as the risk-free rate). "
                   "Past returns do not predict future returns; edit the numbers to test your own view.")
LIMITS = {"equity_return": (0.0, 0.5), "equity_volatility": (0.02, 1.0), "risk_free_rate": (0.0, 0.2)}

# fraction of full Kelly by risk tolerance (our choice; the plan asked for "half or quarter")
FRACTIONS = {"conservative": 0.25, "moderate": 0.35, "aggressive": 0.5}
# (years to goal, highest stock share): a short horizon leaves little time to recover from a crash. OUR choice.
HORIZON_CEILINGS = [(5, 0.40), (10, 0.60), (15, 0.80)]
MAX_SHARE = 1.0          # no leverage
IN_LINE_BAND = 0.10      # within 10 points of the suggestion counts as "in line"


class KellyError(ValueError):
    """Bad input. The message is safe to show."""


# ------------------------------------------------------------------------------------------------ pure formulas
def _num(name: str, v, *, positive=False) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")):
        raise KellyError(f"{name} must be a number.")
    if positive and v <= 0:
        raise KellyError(f"{name} must be above zero.")
    return float(v)


def kelly_fraction(mu: float, r: float, sigma: float) -> float:
    """Full-Kelly share of wealth for one risky asset: (mu - r) / sigma^2. Negative means no edge (do not hold it)."""
    mu, r, sigma = _num("expected return", mu), _num("risk-free rate", r), _num("volatility", sigma, positive=True)
    return (mu - r) / (sigma * sigma)


def discrete_kelly(p: float, b: float) -> float:
    """Classic bet: win probability p, win b times the stake (lose the stake otherwise). f* = p - (1 - p) / b."""
    p, b = _num("win probability", p), _num("payout", b, positive=True)
    if not 0 <= p <= 1:
        raise KellyError("win probability must be between 0 and 1.")
    return p - (1 - p) / b


def multi_asset_kelly(mus: list[float], r: float, cov: list[list[float]], *, allow_short: bool = False) -> list[float]:
    """Mean-variance form: f = inverse(covariance) x (mu - r). Without shorting or leverage, negatives become 0 and the
    weights are scaled down if they add to more than 1 (an approximation: the exact constrained answer needs a solver)."""
    import numpy as np
    n = len(mus)
    if n == 0 or len(cov) != n or any(len(row) != n for row in cov):
        raise KellyError("The covariance matrix must be square and match the number of assets.")
    m = np.array([_num("expected return", x) for x in mus]) - _num("risk-free rate", r)
    c = np.array([[_num("covariance", x) for x in row] for row in cov])
    if not np.allclose(c, c.T) or np.any(np.linalg.eigvalsh(c) <= 1e-12):
        raise KellyError("The covariance matrix must be symmetric and positive definite.")
    f = np.linalg.solve(c, m)
    if not allow_short:
        f = np.clip(f, 0.0, None)
        total = f.sum()
        if total > MAX_SHARE:
            f = f / total * MAX_SHARE
    return [float(x) for x in f]


def horizon_ceiling(years_to_goal: float | None) -> float:
    """Highest stock share we suggest given the years until the money is needed (None = unknown: no extra ceiling)."""
    if years_to_goal is None:
        return MAX_SHARE
    for limit, ceiling in HORIZON_CEILINGS:
        if years_to_goal <= limit:
            return ceiling
    return MAX_SHARE


# ------------------------------------------------------------------------------------------------ the suggestion
@dataclass
class KellyResult:
    full_kelly: float            # raw (mu - r) / sigma^2; may exceed 1 or be negative
    fraction_name: str
    fraction: float              # share of full Kelly used
    fractional: float            # full_kelly x fraction (before caps)
    ceiling: float               # the lowest cap that applies
    suggested: float             # final stock share, 0..1
    limits: list[str] = field(default_factory=list)   # why the number was held down: no_edge | leverage | horizon
    years_to_goal: float | None = None


def suggest(mu: float, r: float, sigma: float, risk_tolerance: str = "moderate", years_to_goal: float | None = None) -> KellyResult:
    key = str(risk_tolerance or "moderate").lower()
    if key not in FRACTIONS:
        raise KellyError("Risk tolerance must be conservative, moderate or aggressive.")
    full = kelly_fraction(mu, r, sigma)
    frac = FRACTIONS[key]
    fractional = full * frac
    h = horizon_ceiling(years_to_goal)
    ceiling = min(MAX_SHARE, h)
    limits = []
    if full <= 0:
        limits.append("no_edge")
    if fractional > MAX_SHARE:
        limits.append("leverage")
    if h < MAX_SHARE and fractional > h:
        limits.append("horizon")
    suggested = max(0.0, min(fractional, ceiling))
    return KellyResult(round(full, 4), key, frac, round(fractional, 4), ceiling, round(suggested, 4), limits, years_to_goal)


SENSITIVITY_RETURN_SHIFTS = [-0.04, -0.03, -0.02, -0.01, 0.0, 0.01]


def sensitivity(mu: float, r: float, sigma: float, risk_tolerance: str, years_to_goal: float | None = None) -> list[dict]:
    """How the suggestion moves if the expected return turns out lower or higher. Kelly is very sensitive to it."""
    rows = []
    for shift in SENSITIVITY_RETURN_SHIFTS:
        res = suggest(max(0.0, mu + shift), r, sigma, risk_tolerance, years_to_goal)
        rows.append({"shift": shift, "expected_return": round(max(0.0, mu + shift), 4), "suggested": res.suggested,
                     "full_kelly": res.full_kelly})
    return rows


def example_bet(p: float = 0.6, b: float = 1.0) -> dict:
    """The coin-flip example for the 'how it works' text: win 60% of the time, win or lose the same amount."""
    f = discrete_kelly(p, b)
    return {"win_probability": p, "payout": b, "kelly": round(max(0.0, f), 4)}


# ------------------------------------------------------------------------------------------ recommendation text
def recommendation(result: KellyResult, current_equity: float | None) -> dict:
    """An item in the same shape as recommendations.ActionItem (as a dict). It informs; it never moves the waterfall."""
    s = result.suggested
    base = {"category": "INVESTMENT", "target_monthly_allocation": 0.0, "monthly_need": 0.0,
            "impacted_metric": "Investment Allocation Sub-Score"}
    why = (f"Kelly sizing maximises long-run growth but is aggressive and very sensitive to the return you assume, so we use "
           f"{result.fraction:.0%} of full Kelly for a {result.fraction_name} investor"
           + (" and limit stocks for your time horizon" if "horizon" in result.limits else "") + ".")
    if current_equity is None:
        return {**base, "priority": 4, "title": "Add Your Holdings to Compare With the Kelly Suggestion",
                "action_description": f"The Kelly-based stock share is {s:.0%}. Enter your investment holdings to see how you compare. {why}"}
    gap = current_equity - s
    if gap > IN_LINE_BAND:
        return {**base, "priority": 3, "title": "Your Stock Share Is Above the Kelly-Based Suggestion",
                "action_description": (f"You hold {current_equity:.0%} in stocks; the suggestion is {s:.0%}. Consider directing new "
                                       f"contributions to bonds or cash until the gap closes. {why}")}
    if gap < -IN_LINE_BAND:
        return {**base, "priority": 4, "title": "Your Stock Share Is Below the Kelly-Based Suggestion",
                "action_description": (f"You hold {current_equity:.0%} in stocks; the suggestion is {s:.0%}. If your time horizon "
                                       f"and nerves allow, new contributions could lean toward diversified stock funds. {why}")}
    return {**base, "priority": 4, "title": "Your Stock Share Is in Line With the Kelly-Based Suggestion",
            "action_description": f"You hold {current_equity:.0%} in stocks; the suggestion is {s:.0%}. {why}"}
