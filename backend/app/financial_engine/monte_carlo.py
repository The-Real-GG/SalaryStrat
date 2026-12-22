"""
Monte Carlo net-worth forecast (Step 12). Pure Python + numpy: no database, no Streamlit. Seeded, so the same inputs always
give the same picture.

WHAT IT DOES. It runs many possible futures (paths) for one household, one year at a time, from today's age to an end age:
  * stocks and bonds earn random yearly returns (log-normal, correlated), or, in "history" mode, whole years drawn at random
    from the real 1928-2025 table (stocks, bonds and bills of the same year together);
  * the invested money is split between stocks and bonds by a fixed share, rebalanced every year; cash earns a fixed rate;
  * until the retirement age you add your contributions (plus any employer match), which grow each year;
  * debts are paid down on their own schedule (APR and payment) and, optionally, a paid-off debt's payment is invested instead;
  * from the retirement age you withdraw your yearly spending (inflated every year), less any other retirement income,
    and keep paying any debt that is left; if the liquid money runs out the path is marked as "ran out" and stays at zero.
Everything is simulated in nominal dollars and reported in today's dollars (divided by the cumulative inflation) unless asked.

WHAT IT LEAVES OUT (and the app says so): taxes, Social Security or pensions unless you enter them as other income,
inflation uncertainty (inflation is one fixed rate), fees, changes in income, one-off events, and fat-tailed market shocks
beyond what the return table or the log-normal curve contains. It is a model of ranges, not a prediction.

Timing conventions: withdrawals are taken at the START of a year (cautious); contributions arrive evenly through the
year, which is modelled as half a year of growth on that year's contributions.
"""
from dataclasses import dataclass, field, replace

import numpy as np

from backend.app.financial_engine import market_data

MODEL_VERSION = "1"
PERCENTILES = (5, 10, 25, 50, 75, 90, 95)
DEFAULT_PATHS = 5000
MAX_PATHS = 20000
DEFAULT_SEED = 20260101
DEFAULT_END_AGE = 95
DEFAULT_INFLATION = 0.025            # same as the retirement analysis in this app
DEFAULT_WITHDRAWAL_RATE = 0.04       # same 4% rule the retirement analysis uses for the target
BOND_RETURN, BOND_VOLATILITY, STOCK_BOND_CORRELATION = 0.0482, 0.0790, 0.02   # Damodaran 1928-2025, see market_data
# default stock share by risk tolerance when the plan has no holdings to read it from (OUR choice)
DEFAULT_EQUITY_SHARE = {"conservative": 0.40, "moderate": 0.60, "aggressive": 0.80}
LIMITS = {"stock_return": (0.0, 0.30), "stock_volatility": (0.0, 0.80), "bond_return": (0.0, 0.20), "bond_volatility": (0.0, 0.50),
          "stock_bond_correlation": (-1.0, 1.0), "inflation": (0.0, 0.15), "cash_rate": (0.0, 0.20), "equity_share": (0.0, 1.0)}
METHODS = ("parametric", "history")


class ForecastError(ValueError):
    """Bad input. The message is safe to show."""


@dataclass(frozen=True)
class Debt:
    balance: float
    apr: float              # yearly, as a fraction (0.065)
    payment: float          # monthly payment


@dataclass(frozen=True)
class Inputs:
    age: int
    retirement_age: int
    end_age: int = DEFAULT_END_AGE
    cash: float = 0.0
    invested: float = 0.0
    other_assets: float = 0.0
    debts: tuple = ()                                   # of Debt
    monthly_contribution: float = 0.0                   # today's dollars, including any employer match
    contribution_growth: float | None = None            # None = same as inflation (flat in today's dollars)
    redirect_debt_payments: bool = True
    retirement_spending: float = 0.0                    # per year, today's dollars
    other_retirement_income: float = 0.0                # per year, today's dollars (pension, Social Security you enter)
    equity_share: float = 0.6
    stock_return: float = market_data.statistics()["stock_return"]
    stock_volatility: float = market_data.statistics()["stock_volatility"]
    bond_return: float = BOND_RETURN
    bond_volatility: float = BOND_VOLATILITY
    stock_bond_correlation: float = STOCK_BOND_CORRELATION
    cash_rate: float = 0.0341
    inflation: float = DEFAULT_INFLATION
    method: str = "parametric"
    paths: int = DEFAULT_PATHS
    seed: int = DEFAULT_SEED


@dataclass
class Result:
    inputs: Inputs
    ages: np.ndarray                    # age at the start of each column, age .. end_age
    net_worth: np.ndarray               # paths x ages, in TODAY's dollars
    ran_out_age: np.ndarray             # per path: age when liquid money hit zero, or -1
    liquid_at_retirement: np.ndarray    # per path, today's dollars (investments + cash at the retirement age)
    deflator: np.ndarray                # (1 + inflation) ** years, to turn today's dollars into future dollars
    debt_path: np.ndarray               # nominal debt balance at each age (same for every path)
    version: str = MODEL_VERSION


# ------------------------------------------------------------------------------------------------------ validation
def _num(name: str, v) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float, np.floating, np.integer)) or v != v or abs(v) == float("inf"):
        raise ForecastError(f"{name} must be a number.")
    return float(v)


def validate(i: Inputs) -> None:
    for name in ("age", "retirement_age", "end_age", "paths", "seed"):
        if isinstance(getattr(i, name), bool) or not isinstance(getattr(i, name), (int, np.integer)):
            raise ForecastError(f"{name.replace('_', ' ').capitalize()} must be a whole number.")
    if not 0 <= i.age <= 100:
        raise ForecastError("Age must be between 0 and 100.")
    if i.end_age <= i.age:
        raise ForecastError("The forecast must end after your current age.")
    if i.end_age > 110:
        raise ForecastError("The forecast can run to age 110 at most.")
    if i.retirement_age < i.age:
        raise ForecastError("Retirement age cannot be before your current age.")
    if i.retirement_age > i.end_age:
        raise ForecastError("Retirement age cannot be after the forecast end age.")
    if not 100 <= i.paths <= MAX_PATHS:
        raise ForecastError(f"Number of simulations must be between 100 and {MAX_PATHS}.")
    if i.method not in METHODS:
        raise ForecastError("Unknown simulation method.")
    for name in ("cash", "invested", "other_assets", "monthly_contribution", "retirement_spending", "other_retirement_income"):
        if _num(name, getattr(i, name)) < 0:
            raise ForecastError(f"{name.replace('_', ' ').capitalize()} cannot be negative.")
    for name, (lo, hi) in LIMITS.items():
        v = _num(name, getattr(i, name))
        if not lo <= v <= hi:
            raise ForecastError(f"{name.replace('_', ' ').capitalize()} must be between {lo:.0%} and {hi:.0%}.")
    if i.contribution_growth is not None and not -0.05 <= _num("contribution growth", i.contribution_growth) <= 0.15:
        raise ForecastError("Contribution growth must be between -5% and 15%.")
    for d in i.debts:
        if d.balance < 0 or d.payment < 0 or not 0 <= d.apr <= 1:
            raise ForecastError("Debt balance, payment and APR must be valid.")


# ---------------------------------------------------------------------------------------------------- debt schedule
def debt_schedule(debts, years: int) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic, monthly. Returns (balance at the start of each year, 0..years; amount paid in each year, nominal)."""
    balance = np.zeros(years + 1)
    paid = np.zeros(years)
    for d in debts:
        b = float(d.balance)
        balance[0] += b
        for y in range(years):
            total = 0.0
            for _ in range(12):
                if b <= 0.005:
                    b = 0.0
                    break
                due = b * d.apr / 12.0
                pay = min(d.payment, b + due)
                b = b + due - pay
                total += pay
            paid[y] += total
            balance[y + 1] += max(b, 0.0)
    return balance, paid


def _log_params(mean: float, sd: float) -> tuple[float, float]:
    """Mean and standard deviation of ln(1 + return) so that the return has the given arithmetic mean and std. dev."""
    if sd <= 0:
        return float(np.log1p(mean)), 0.0
    var = np.log1p((sd / (1.0 + mean)) ** 2)
    return float(np.log1p(mean) - var / 2.0), float(np.sqrt(var))


def yearly_returns(i: Inputs, rng: np.random.Generator, years: int) -> tuple[np.ndarray, np.ndarray]:
    """(stock returns, bond returns), each paths x years, as fractions."""
    n = i.paths
    if i.method == "history":
        data = market_data.table()
        pick = rng.integers(0, len(data), size=(n, years))
        return data[pick, 0], data[pick, 2]
    mu_s, sg_s = _log_params(i.stock_return, i.stock_volatility)
    mu_b, sg_b = _log_params(i.bond_return, i.bond_volatility)
    z1 = rng.standard_normal((n, years))
    z2 = rng.standard_normal((n, years))
    rho = i.stock_bond_correlation
    z2 = rho * z1 + np.sqrt(max(0.0, 1.0 - rho * rho)) * z2
    return np.expm1(mu_s + sg_s * z1), np.expm1(mu_b + sg_b * z2)


# --------------------------------------------------------------------------------------------------------- simulate
def simulate(i: Inputs) -> Result:
    validate(i)
    years = i.end_age - i.age
    rng = np.random.default_rng(i.seed)
    stock, bond = yearly_returns(i, rng, years)
    port = i.equity_share * stock + (1.0 - i.equity_share) * bond           # rebalanced every year
    infl = i.inflation
    growth = infl if i.contribution_growth is None else i.contribution_growth
    n = i.paths
    debt_bal, debt_paid = debt_schedule(i.debts, years)
    scheduled_payments = float(sum(d.payment for d in i.debts)) * 12.0       # a year of every payment; what is not paid is freed

    invested = np.full(n, float(i.invested))
    cash = np.full(n, float(i.cash))
    ran_out = np.full(n, -1, dtype=np.int64)
    net = np.zeros((n, years + 1))
    liquid_ret = np.full(n, np.nan)
    deflator = (1.0 + infl) ** np.arange(years + 1)
    other0 = float(i.other_assets)

    def record(t: int) -> None:
        net[:, t] = (invested + cash + other0 * deflator[t] - debt_bal[t]) / deflator[t]

    retire_t = i.retirement_age - i.age
    for t in range(years + 1):
        if t == retire_t:
            liquid_ret = (invested + cash) / deflator[t]
        record(t)
        if t == years:
            break
        age_now = i.age + t
        if age_now < i.retirement_age:
            c = i.monthly_contribution * 12.0 * (1.0 + growth) ** t                 # nominal, grown from today
            if i.redirect_debt_payments:
                c += max(0.0, scheduled_payments - debt_paid[t])                       # payments no longer needed
            invested = invested * (1.0 + port[:, t]) + c * np.sqrt(1.0 + port[:, t])
            cash = cash * (1.0 + i.cash_rate)
        else:
            need = max(0.0, (i.retirement_spending - i.other_retirement_income)) * deflator[t] + debt_paid[t]
            take_inv = np.minimum(invested, need)
            invested = invested - take_inv
            short = need - take_inv
            take_cash = np.minimum(cash, short)
            cash = cash - take_cash
            broke = (short - take_cash) > 1e-9
            newly = broke & (ran_out < 0)
            ran_out[newly] = age_now
            invested = invested * (1.0 + port[:, t])
            cash = cash * (1.0 + i.cash_rate)
            invested[broke] = 0.0
            cash[broke] = 0.0
    if retire_t > years:
        liquid_ret = (invested + cash) / deflator[years]
    return Result(i, np.arange(i.age, i.end_age + 1), net.astype(np.float32), ran_out, liquid_ret, deflator, debt_bal)


# --------------------------------------------------------------------------------------------------------- readouts
def _col(r: Result, age: int) -> int:
    if not r.ages[0] <= age <= r.ages[-1]:
        raise ForecastError(f"Pick an age between {r.ages[0]} and {r.ages[-1]}.")
    return int(age - r.ages[0])


def net_worth_at(r: Result, age: int, *, real: bool = True) -> np.ndarray:
    col = _col(r, age)
    values = r.net_worth[:, col].astype(float)
    return values if real else values * r.deflator[col]


def percentile_table(r: Result, *, real: bool = True, levels=PERCENTILES) -> dict:
    """{'ages': [...], 5: [...], 10: [...], ...}: net worth percentiles at every age."""
    scale = np.ones(len(r.ages)) if real else r.deflator
    pct = np.percentile(r.net_worth.astype(float), list(levels), axis=0) * scale
    return {"ages": [int(a) for a in r.ages], **{int(q): [float(v) for v in row] for q, row in zip(levels, pct)}}


def summary_at(r: Result, age: int, *, real: bool = True) -> dict:
    values = net_worth_at(r, age, real=real)
    p = np.percentile(values, PERCENTILES)
    return {"age": int(age), **{int(q): float(v) for q, v in zip(PERCENTILES, p)}, "mean": float(values.mean())}


def probability_at_least(r: Result, age: int, amount: float, *, real: bool = True) -> float:
    return float(np.mean(net_worth_at(r, age, real=real) >= amount))


def histogram_at(r: Result, age: int, *, bins: int = 30, real: bool = True) -> list[dict]:
    """Bars for a chart of the spread of net worth at one age: [{'low', 'high', 'share'}], shares add up to 1."""
    values = net_worth_at(r, age, real=real)
    lo, hi = np.percentile(values, [1, 99])                                   # trim extreme tails so the bars stay readable
    if hi - lo < 1e-9:
        hi = lo + 1.0
    edges = np.linspace(lo, hi, bins + 1)
    counts, _ = np.histogram(np.clip(values, lo, hi), bins=edges)
    return [{"low": float(edges[k]), "high": float(edges[k + 1]), "share": float(counts[k] / len(values))} for k in range(bins)]


def retirement_readout(r: Result, target: float | None) -> dict:
    """Chances at the retirement age and afterwards. `target` is the nest egg wanted, in today's dollars (None = no target)."""
    i = r.inputs
    liquid = r.liquid_at_retirement
    out = {"retirement_age": i.retirement_age, "end_age": i.end_age,
           "liquid_median": float(np.median(liquid)), "liquid_p10": float(np.percentile(liquid, 10)),
           "liquid_p90": float(np.percentile(liquid, 90)),
           "target": None if target is None else float(target),
           "p_target": None if not target else float(np.mean(liquid >= target))}
    if i.retirement_spending > 0 and i.retirement_age < i.end_age:
        ran = r.ran_out_age >= 0
        out["p_ran_out"] = float(ran.mean())
        out["p_lasts"] = float(1.0 - ran.mean())
        out["median_ran_out_age"] = float(np.median(r.ran_out_age[ran])) if ran.any() else None
        out["p_ran_out_by_85"] = float(np.mean((r.ran_out_age >= 0) & (r.ran_out_age <= 85))) if i.end_age >= 85 else None
    else:
        out.update(p_ran_out=None, p_lasts=None, median_ran_out_age=None, p_ran_out_by_85=None)
    return out


def deterministic_median_check(i: Inputs) -> np.ndarray:
    """Net worth in today's dollars if every year returned exactly the average (no randomness). Used by the tests and by
    the page's "no ups and downs" reference line."""
    flat = replace(i, stock_volatility=0.0, bond_volatility=0.0, method="parametric", paths=100)
    return np.median(simulate(flat).net_worth, axis=0).astype(float)
