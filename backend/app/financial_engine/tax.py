"""
Federal income tax and payroll tax estimates (Step 8). Pure Python: no database, no Streamlit.
Figures come from tax_data.TAX_YEARS. These are planning estimates, never tax advice.
"""
import datetime
from dataclasses import dataclass

from backend.app.financial_engine import tax_data as D


class TaxError(ValueError):
    pass


@dataclass(frozen=True)
class YearChoice:
    year: int                 # the year whose figures are used
    requested: int
    fallback: bool            # True when `requested` isn't in the data and the nearest year was used

    @property
    def note(self) -> str | None:
        return (f"{self.requested} figures aren't published yet, so {self.year} figures are used."
                if self.fallback and self.requested > self.year else
                f"No {self.requested} figures are stored, so {self.year} figures are used." if self.fallback else None)


def available_years() -> list[int]:
    return sorted(D.TAX_YEARS)


def choose_year(requested: int | None = None, today: datetime.date | None = None) -> YearChoice:
    """The requested year if we have it; otherwise the nearest year we do have."""
    want = int(requested or (today or datetime.date.today()).year)
    years = available_years()
    if want in D.TAX_YEARS:
        return YearChoice(want, want, False)
    nearest = max(years) if want > max(years) else min(years)
    return YearChoice(nearest, want, True)


def year_data(year: int) -> dict:
    if year not in D.TAX_YEARS:
        raise TaxError(f"No tax data for {year}.")
    return D.TAX_YEARS[year]


def _status(status: str) -> str:
    if status not in D.FILING_STATUSES:
        raise TaxError(f"Filing status must be one of {', '.join(D.FILING_STATUSES)}.")
    return status


def _money(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise TaxError("Amounts must be numbers.") from None
    if v != v or v in (float("inf"), float("-inf")):
        raise TaxError("Amounts must be finite numbers.")
    return max(v, 0.0)


def standard_deduction(year: int, status: str) -> float:
    return float(year_data(year)["standard_deduction"][_status(status)])


def federal_income_tax(taxable_income: float, year: int, status: str) -> float:
    """Tax on TAXABLE income (after the deduction), summed across the brackets."""
    tops = year_data(year)["bracket_tops"][_status(status)]
    income, tax, lower = _money(taxable_income), 0.0, 0.0
    for rate, top in zip(D.BRACKET_RATES, tops + (float("inf"),)):
        if income <= lower:
            break
        tax += (min(income, top) - lower) * rate
        lower = top
    return round(tax, 2)


def marginal_rate(taxable_income: float, year: int, status: str) -> float:
    """The rate on the next dollar of taxable income."""
    tops = year_data(year)["bracket_tops"][_status(status)]
    income = _money(taxable_income)
    for rate, top in zip(D.BRACKET_RATES, tops + (float("inf"),)):
        if income < top:
            return rate
    return D.BRACKET_RATES[-1]


def payroll_tax(wages: float, year: int, status: str = "single") -> dict:
    """Employee-side Social Security + Medicare (+ Additional Medicare) on one person's wages.
    `status` only sets the Additional Medicare threshold used for withholding-style estimates."""
    w = _money(wages)
    base = year_data(year)["social_security_wage_base"]
    ss = min(w, base) * D.SOCIAL_SECURITY_RATE
    med = w * D.MEDICARE_RATE
    extra = max(0.0, w - D.ADDITIONAL_MEDICARE_THRESHOLD[_status(status)]) * D.ADDITIONAL_MEDICARE_RATE
    return {"social_security": round(ss, 2), "medicare": round(med + extra, 2), "total": round(ss + med + extra, 2)}


@dataclass(frozen=True)
class TakeHome:
    year: int
    status: str
    gross: list[float]                  # per earner
    pretax: list[float]                 # per earner, annual pre-tax deferrals assumed
    federal_tax: list[float]            # per earner (joint tax shared in proportion to taxable pay)
    payroll_tax: list[float]
    state_tax: list[float]
    take_home_annual: list[float]
    taxable_income: float
    marginal_rate: float

    @property
    def take_home_monthly(self) -> list[float]:
        return [round(x / 12, 2) for x in self.take_home_annual]

    @property
    def effective_rate(self) -> float:
        g = sum(self.gross)
        return 0.0 if g <= 0 else 1 - sum(self.take_home_annual) / g


def estimate_take_home(gross: list[float], year: int, status: str = "single", state_rate: float = 0.0,
                       pretax: list[float] | None = None) -> TakeHome:
    """Take-home pay for one or two earners. A married-filing-jointly household is taxed on combined income
    and the federal bill is shared in proportion to each person's taxable pay. `pretax` are annual pre-tax
    deferrals (401(k), HSA) that lower income and income tax but not Social Security / Medicare wages."""
    _status(status)
    if not 1 <= len(gross) <= 2:
        raise TaxError("Provide one or two earners.")
    if status == "single" and len(gross) == 2:
        raise TaxError("A single filer has one earner.")
    if not 0 <= float(state_rate) <= 0.2:
        raise TaxError("State tax rate must be between 0% and 20%.")
    g = [_money(x) for x in gross]
    p = [min(_money(x), gi) for x, gi in zip(pretax or [0.0] * len(g), g)]
    taxable_each = [gi - pi for gi, pi in zip(g, p)]
    taxable = max(sum(taxable_each) - standard_deduction(year, status), 0.0)
    fed_total = federal_income_tax(taxable, year, status)
    total_pay = sum(taxable_each)
    shares = [(t / total_pay if total_pay > 0 else 1 / len(g)) for t in taxable_each]
    fed = [round(fed_total * s, 2) for s in shares]
    pay = [payroll_tax(gi, year, status)["total"] for gi in g]
    st = [round(t * state_rate, 2) for t in taxable_each]      # flat rate on pay after pre-tax deferrals
    net = [round(gi - pi - f - py - s, 2) for gi, pi, f, py, s in zip(g, p, fed, pay, st)]   # pay you can spend
    return TakeHome(year, status, g, p, fed, pay, st, net, round(taxable, 2), marginal_rate(taxable, year, status))


# ---------------------------------------------------------------------------- contribution limits
def phase_out_limit(limit: float, magi: float, bottom: float, top: float) -> float:
    """IRS phase-out: full limit at or below `bottom`, zero at or above `top`; in between the limit shrinks
    in proportion, rounded UP to the next $10, never below $200 while any room is left."""
    if magi <= bottom:
        return float(limit)
    if magi >= top:
        return 0.0
    reduced = limit * (top - magi) / (top - bottom)
    rounded = -(-reduced // 10) * 10
    return float(min(limit, max(200.0, rounded)))


def ira_limit(year: int, age: int | None) -> float:
    d = year_data(year)
    return float(d["ira_limit"] + (d["ira_catch_up"] if age is not None and age >= 50 else 0))


def roth_ira_limit(year: int, status: str, magi: float, age: int | None) -> float:
    lo, hi = year_data(year)["roth_phase_out"][_status(status)]
    return phase_out_limit(ira_limit(year, age), _money(magi), lo, hi)


def k401_limit(year: int, age: int | None) -> float:
    """Employee deferral limit for 401(k)/403(b)/457(b)/TSP, with catch-up (50+) and the higher 60-63 catch-up."""
    d = year_data(year)
    if age is None or age < 50:
        return float(d["k401_deferral"])
    extra = d["k401_catch_up_60_63"] if 60 <= age <= 63 else d["k401_catch_up"]
    return float(d["k401_deferral"] + extra)


def hsa_limit(year: int, coverage: str, ages: list[int | None]) -> float:
    """coverage: 'none' | 'self' | 'family'. Each HSA holder aged 55+ adds the catch-up (family: each spouse)."""
    d = year_data(year)
    if coverage == "none":
        return 0.0
    if coverage not in ("self", "family"):
        raise TaxError("HSA coverage must be none, self or family.")
    holders = ages[:1] if coverage == "self" else ages
    return float(d["hsa_self" if coverage == "self" else "hsa_family"]
                 + d["hsa_catch_up"] * sum(1 for a in holders if a is not None and a >= 55))
