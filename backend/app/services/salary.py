"""
Salary parsing and normalisation (Step 6). Pure Python: no database, no Streamlit.

People describe pay in many ways: "$85,000", "85k", "$42.50/hr", "3,500 biweekly", "7,083 a month".
`parse_salary` turns any of those into (amount, basis); `annualize` / `monthly` turn (amount, basis)
into comparable gross figures. Everything the household-income service stores goes through here.

Conventions
  * basis is one of PERIODS: year, month, semimonthly (24 pay days), biweekly (26), week (52), hour.
  * Hourly pay needs hours per week and weeks per year (defaults 40 and 52).
  * A figure with no unit takes the caller's default basis, and `assumed_basis` says so.
"""
import re
from dataclasses import dataclass, field

from backend.app.financial_engine import tax
from backend.app.financial_engine import tax_data as D

DEFAULT_HOURS_PER_WEEK = 40.0
DEFAULT_WEEKS_PER_YEAR = 52.0
MAX_ANNUAL_GROSS = 50_000_000.0

# basis -> pay periods per year (hourly is computed from hours and weeks instead)
PERIODS = {"year": 1, "month": 12, "semimonthly": 24, "biweekly": 26, "week": 52}
BASES = tuple(PERIODS) + ("hour",)
BASIS_LABELS = {"year": "per year", "month": "per month", "semimonthly": "twice a month",
                "biweekly": "every 2 weeks", "week": "per week", "hour": "per hour"}


class SalaryParseError(ValueError):
    """The text could not be understood as a pay amount. The message is safe to show to the user."""


@dataclass
class ParsedSalary:
    amount: float
    basis: str
    assumed_basis: bool = False                      # True when the text had no unit and the default was used
    warnings: list[str] = field(default_factory=list)


# Checked in this order, so "semi-monthly" is not read as "monthly" and "biweekly" is not read as "weekly".
_UNITS = [
    ("semimonthly", r"semi[\s-]?monthly|twice\s+(?:a|per|each)?\s*month(?:ly)?|2x\s*(?:a|per)?\s*month|24\s*(?:pay\s*)?periods"),
    ("biweekly", r"bi[\s-]?weekly|every\s+(?:2|two)\s+weeks?|every\s+other\s+week|fortnight(?:ly)?|26\s*(?:pay\s*)?periods"),
    ("hour", r"hourly|hours?|hrs?|/\s*h\b"),
    ("week", r"weekly|weeks?|wks?|/\s*w\b"),
    ("month", r"monthly|months?|mos?|/\s*m\b"),
    ("year", r"annual(?:ly)?|years?|yearly|yrs?|per\s+annum|p\.?a\.?|/\s*y\b"),
]
_FILLER = {"per", "a", "an", "each", "every", "paid", "pay", "salary", "gross", "before", "tax", "taxes", "usd",
           "dollar", "dollars", "us", "of", "is", "i", "make", "earn", "about", "around", "roughly", "approx",
           "approximately", "at", "base", "income", "wage", "wages", "rate", "take", "home", "net", "after"}
_NUMBER = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?|\.\d+)\s*([km])?(?![a-z\d.])", re.I)
_RANGE = re.compile(r"\d\s*[k]?\s*(?:-|\u2013|\u2014|to)\s*\$?\s*\d", re.I)


def _clean(text: str) -> str:
    return re.sub(r"[$,\u00a0]", "", text.lower()).strip()


def parse_salary(text, default_basis: str = "year") -> ParsedSalary:
    """Understand a pay amount typed by a person. Raises SalaryParseError with a friendly message."""
    if default_basis not in BASES:
        raise ValueError(f"unknown basis {default_basis!r}")
    if text is None or not str(text).strip():
        raise SalaryParseError("Enter your pay, for example 85000, 85k, $42.50/hr or 3,500 biweekly.")
    raw = str(text)
    t = _clean(raw)
    if t.startswith("-") or t.startswith("("):
        raise SalaryParseError("Pay can't be negative.")
    if _RANGE.search(t):
        raise SalaryParseError("Enter one amount rather than a range \u2014 your best estimate of what you actually earn.")
    found = list(_NUMBER.finditer(t))
    numbers = [m for m in found]
    if not numbers:
        raise SalaryParseError(f"I couldn't find an amount in \u201c{raw.strip()}\u201d. Try something like 85000, 85k or $42/hr.")
    first = numbers[0]
    number_text = first.group(1)
    suffix = (first.group(2) or "").lower()
    rest = (t[:first.start()] + " " + t[first.end():])
    # A second number is only acceptable as a unit hint such as "24 periods" or "2x a month".
    amount = float(number_text) * {"k": 1_000, "m": 1_000_000, "": 1}[suffix]

    basis = None
    remainder = rest
    for key, pattern in _UNITS:
        m = re.search(pattern, remainder)
        if m:
            basis = key
            remainder = remainder[:m.start()] + " " + remainder[m.end():]
            break
    leftovers = [w for w in re.findall(r"[a-z]+", remainder) if w not in _FILLER]
    if leftovers:
        raise SalaryParseError(f"I couldn't understand \u201c{' '.join(leftovers)}\u201d in your pay. "
                               "Try an amount with a unit, like 85k a year or $42/hr.")
    if re.search(r"\d", re.sub(r"\s", "", remainder)):
        raise SalaryParseError("Enter just one amount (with how often you're paid, if you like).")

    assumed = basis is None
    basis = basis or default_basis
    if amount <= 0:
        raise SalaryParseError("Pay must be more than $0.")

    warnings = []
    if assumed and basis == "year" and amount < 1_000:
        warnings.append(f"${amount:,.0f} a year looks very low. If that's an hourly wage, add \u201c/hr\u201d.")
    if basis == "hour" and amount > 1_000:
        warnings.append(f"${amount:,.0f} an hour looks very high. Double-check the amount.")
    if basis == "month" and amount > 1_000_000:
        warnings.append("That monthly amount looks very high. Double-check it.")
    return ParsedSalary(round(amount, 2), basis, assumed, warnings)


def periods_per_year(basis: str, hours_per_week: float = DEFAULT_HOURS_PER_WEEK,
                     weeks_per_year: float = DEFAULT_WEEKS_PER_YEAR) -> float:
    if basis == "hour":
        return float(hours_per_week) * float(weeks_per_year)
    try:
        return float(PERIODS[basis])
    except KeyError:
        raise ValueError(f"unknown basis {basis!r}")


def annualize(amount: float, basis: str, hours_per_week: float = DEFAULT_HOURS_PER_WEEK,
              weeks_per_year: float = DEFAULT_WEEKS_PER_YEAR) -> float:
    """Gross base pay per year (bonus not included)."""
    return round(float(amount) * periods_per_year(basis, hours_per_week, weeks_per_year), 2)


def monthly(amount: float, basis: str, hours_per_week: float = DEFAULT_HOURS_PER_WEEK,
            weeks_per_year: float = DEFAULT_WEEKS_PER_YEAR) -> float:
    return round(annualize(amount, basis, hours_per_week, weeks_per_year) / 12, 2)


def format_pay(amount: float, basis: str) -> str:
    """The text that goes back into the pay box; parse_salary reads it back to the same value."""
    cents = abs(amount - round(amount)) > 0.004
    return f"${amount:,.2f}" + f" {BASIS_LABELS[basis]}" if cents else f"${amount:,.0f} {BASIS_LABELS[basis]}"


# ------------------------------------------------------------------------ take-home estimate
# Step 8: real federal brackets, the standard deduction and payroll taxes for the chosen tax year
# (financial_engine/tax.py + tax_data.py, with source links). Still an ESTIMATE: no itemised deductions,
# credits, local taxes or pre-tax benefits, and state tax is one flat rate the person types in.
def estimate_take_home_monthly(annual_base_gross: float, year: int | None = None, status: str = "single",
                               state_rate: float = 0.0) -> float:
    """Monthly take-home from base pay for ONE earner. Always label the result as an estimate."""
    gross = max(float(annual_base_gross), 0.0)
    if gross == 0:
        return 0.0
    return tax.estimate_take_home([gross], tax.choose_year(year).year, status, state_rate).take_home_monthly[0]


def estimated_tax_rate(annual_gross: float, year: int | None = None, status: str = "single",
                       state_rate: float = 0.0) -> float:
    """Share of gross that goes to tax (federal + payroll + the state rate) at that income."""
    gross = max(float(annual_gross), 0.0)
    if gross == 0:
        return D.SOCIAL_SECURITY_RATE + D.MEDICARE_RATE
    return round(tax.estimate_take_home([gross], tax.choose_year(year).year, status, state_rate).effective_rate, 4)
