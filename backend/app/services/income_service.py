"""
Household income (Step 6): one earner or two.

The single place that turns "what the person typed" into the numbers the financial engine reads.

  * `save_household` parses each earner's pay ("85k", "$42/hr", "3,500 biweekly"), stores the earners,
    and rewrites the household totals on the `income` row (which is what the engine adapter reads).
  * `get_household` reads it all back as plain objects for the UI.
  * Plans saved before Step 6 only have the totals; `get_household` presents them as one earner (and the
    first save stores it properly), so nothing a user entered is lost.

Take-home pay: if an earner doesn't know it, it is ESTIMATED from salary (salary.estimate_take_home_monthly)
and flagged `take_home_estimated`, so screens and the engine notes can say so. Since Step 8 the estimate uses the
chosen tax year's real federal brackets and payroll taxes (financial_engine/tax.py); a dual-income household is
taxed jointly.
"""
from dataclasses import dataclass, field, replace

from sqlalchemy.orm import Session

from backend.app.financial_engine import tax
from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories.errors import ValidationError
from backend.app.services import salary as sal

POSITION_NAMES = {1: "You", 2: "Partner"}


@dataclass
class EarnerInput:
    """What the UI hands over for one person. `pay_text` is free text; `default_basis` applies if it has no unit."""
    pay_text: str = ""
    default_basis: str = "year"
    label: str = ""
    hours_per_week: float = sal.DEFAULT_HOURS_PER_WEEK
    weeks_per_year: float = sal.DEFAULT_WEEKS_PER_YEAR
    annual_bonus: float = 0.0
    take_home_monthly: float | None = None          # None or 0 = "estimate it for me"


@dataclass
class EarnerSummary:
    position: int
    label: str
    pay_amount: float
    pay_basis: str
    hours_per_week: float
    weeks_per_year: float
    annual_bonus: float
    take_home_input: float | None
    annual_base_gross: float = 0.0
    monthly_base_gross: float = 0.0
    take_home_monthly: float = 0.0
    take_home_estimated: bool = False

    @property
    def display_name(self) -> str:
        return self.label or POSITION_NAMES.get(self.position, f"Earner {self.position}")

    @property
    def pay_text(self) -> str:
        return sal.format_pay(self.pay_amount, self.pay_basis) if self.pay_amount > 0 else ""

    @property
    def annual_gross_with_bonus(self) -> float:
        return self.annual_base_gross + self.annual_bonus


@dataclass
class HouseholdIncome:
    household_type: str = "single"
    earners: list[EarnerSummary] = field(default_factory=list)
    other_monthly_income: float = 0.0
    from_legacy_totals: bool = False        # True when built from pre-Step-6 totals (never saved as earners)
    tax_year: int | None = None             # year whose rules produced the estimates (None = none were needed)
    estimated_rate: float = 0.0             # share of gross that went to tax in the estimate

    @property
    def monthly_base_gross(self) -> float:
        return round(sum(e.monthly_base_gross for e in self.earners), 2)

    @property
    def annual_bonus(self) -> float:
        return round(sum(e.annual_bonus for e in self.earners), 2)

    @property
    def annual_gross(self) -> float:
        return round(sum(e.annual_gross_with_bonus for e in self.earners), 2)

    @property
    def monthly_take_home(self) -> float:
        """Take-home from jobs, plus other take-home income."""
        return round(sum(e.take_home_monthly for e in self.earners) + self.other_monthly_income, 2)

    @property
    def uses_estimate(self) -> bool:
        return any(e.take_home_estimated for e in self.earners)

    def share(self, earner: EarnerSummary) -> float:
        total = self.annual_gross
        return earner.annual_gross_with_bonus / total if total else 0.0


@dataclass
class SaveResult:
    household: HouseholdIncome
    warnings: list[str] = field(default_factory=list)

    def message(self) -> str:
        return " ".join(["Saved."] + self.warnings)


# ------------------------------------------------------------------------------- reading
def summarize_earner(row) -> EarnerSummary:
    """Works on a stored IncomeEarner or any object with the same attributes."""
    amount = float(row.pay_amount or 0)
    hours = float(row.hours_per_week or sal.DEFAULT_HOURS_PER_WEEK)
    weeks = float(row.weeks_per_year or sal.DEFAULT_WEEKS_PER_YEAR)
    annual = sal.annualize(amount, row.pay_basis, hours, weeks)
    given = None if row.take_home_monthly is None else float(row.take_home_monthly)
    use_estimate = (given is None or given <= 0) and annual > 0
    return EarnerSummary(
        position=int(row.position), label=(row.label or "").strip(), pay_amount=amount, pay_basis=row.pay_basis,
        hours_per_week=hours, weeks_per_year=weeks, annual_bonus=float(row.annual_bonus or 0), take_home_input=given,
        annual_base_gross=annual, monthly_base_gross=round(annual / 12, 2),
        take_home_monthly=sal.estimate_take_home_monthly(annual) if use_estimate else float(given or 0),
        take_home_estimated=use_estimate)


def household_from_portfolio(portfolio) -> HouseholdIncome:
    """Build the household view from an already-loaded portfolio (no queries)."""
    income = portfolio.income
    other = float(income.other_monthly_income) if income else 0.0
    htype = income.household_type if income else "single"
    earners = [summarize_earner(r) for r in sorted(portfolio.earners, key=lambda r: r.position)]
    legacy = False
    if not earners and income is not None and (income.gross_monthly_income > 0 or income.net_monthly_income > 0):
        legacy = True
        earners = [summarize_earner(_Row(position=1, label="", pay_amount=income.gross_monthly_income, pay_basis="month",
                                         hours_per_week=sal.DEFAULT_HOURS_PER_WEEK, weeks_per_year=sal.DEFAULT_WEEKS_PER_YEAR,
                                         annual_bonus=income.annual_bonus,
                                         take_home_monthly=income.net_monthly_income or None))]
    household = HouseholdIncome(household_type=htype, earners=earners, other_monthly_income=other, from_legacy_totals=legacy)
    return _apply_tax_estimates(household, portfolio.tax_profile)


def _apply_tax_estimates(household: HouseholdIncome, profile) -> HouseholdIncome:
    """Fill in take-home pay for earners who left it blank, using the tax year's real rules (Step 8).
    A dual-income household is taxed jointly on both salaries together, then each person's share is used."""
    if not household.uses_estimate:
        return household
    year = tax.choose_year(profile.tax_year if profile else None).year
    state_rate = float(profile.state_tax_rate) if profile and profile.state_tax_rate else 0.0
    status = "married_joint" if household.household_type == "dual" else "single"
    gross = [e.annual_base_gross for e in household.earners]
    if status == "single":
        gross = gross[:1]
    est = tax.estimate_take_home(gross, year, status, state_rate)
    earners = [replace(e, take_home_monthly=est.take_home_monthly[i])
               if e.take_home_estimated and i < len(est.take_home_monthly) else e
               for i, e in enumerate(household.earners)]
    return replace(household, earners=earners, tax_year=year, estimated_rate=round(est.effective_rate, 4))


@dataclass
class _Row:
    position: int
    label: str
    pay_amount: float
    pay_basis: str
    hours_per_week: float
    weeks_per_year: float
    annual_bonus: float
    take_home_monthly: float | None


def get_household(db: Session, user_id: int, portfolio_id: int) -> HouseholdIncome:
    return household_from_portfolio(pr.load_full_portfolio(db, user_id, portfolio_id))


def estimate_note(household: HouseholdIncome) -> str | None:
    """A sentence for the analysis notes when take-home pay was estimated, else None."""
    names = [e.display_name for e in household.earners if e.take_home_estimated]
    if not names:
        return None
    year = f" using {household.tax_year} federal tax rules and payroll taxes" if household.tax_year else ""
    return (f"Take-home pay for {' and '.join(names)} was estimated from salary{year} (about "
            f"{household.estimated_rate * 100:.0f}% goes to taxes). Enter your real take-home pay for a more accurate score.")


# ------------------------------------------------------------------------------- saving
def _parse_earner(who: str, e: EarnerInput, *, required: bool) -> tuple[sal.ParsedSalary | None, list[str]]:
    text = (e.pay_text or "").strip()
    if not text:
        if required:
            raise ValidationError(f"{who}: enter a pay amount, or switch to a single income.")
        return None, []
    try:
        parsed = sal.parse_salary(text, e.default_basis)
    except sal.SalaryParseError as exc:
        raise ValidationError(f"{who}: {exc}") from None
    return parsed, [f"{who}: {w}" for w in parsed.warnings]


def save_household(db: Session, user_id: int, portfolio_id: int, *, household_type: str,
                   earners: list[EarnerInput], other_monthly_income: float = 0.0) -> SaveResult:
    if household_type not in ("single", "dual"):
        raise ValidationError("household_type must be 'single' or 'dual'.")
    wanted = 2 if household_type == "dual" else 1
    if len(earners) < wanted:
        raise ValidationError(f"A {'two-income' if wanted == 2 else 'single-income'} household needs {wanted} earner(s).")
    earners = earners[:wanted]
    pr.get_portfolio(db, user_id, portfolio_id)          # ownership check before anything else

    rows, warnings = [], []
    for pos, e in enumerate(earners, start=1):
        who = (e.label or "").strip() or POSITION_NAMES[pos]
        parsed, warns = _parse_earner(who, e, required=(household_type == "dual"))
        warnings += warns
        if e.hours_per_week is None or not 0 < float(e.hours_per_week) <= 100:
            raise ValidationError(f"{who}: hours per week must be between 1 and 100.")
        if e.weeks_per_year is None or not 0 < float(e.weeks_per_year) <= 52:
            raise ValidationError(f"{who}: weeks worked per year must be between 1 and 52.")
        amount, basis = (parsed.amount, parsed.basis) if parsed else (0.0, e.default_basis)
        annual = sal.annualize(amount, basis, e.hours_per_week, e.weeks_per_year)
        if annual > sal.MAX_ANNUAL_GROSS:
            raise ValidationError(f"{who}: that works out to more than ${sal.MAX_ANNUAL_GROSS:,.0f} a year, which looks like a typo.")
        bonus = float(e.annual_bonus or 0)
        if bonus < 0:
            raise ValidationError(f"{who}: the bonus can't be negative.")
        take_home = float(e.take_home_monthly) if e.take_home_monthly else None     # 0/None -> estimate
        if take_home is not None and take_home < 0:
            raise ValidationError(f"{who}: take-home pay can't be negative.")
        if take_home is not None and take_home > annual / 12 + bonus / 12 + 0.005:
            raise ValidationError(f"{who}: take-home pay (${take_home:,.0f}/month) can't be more than gross pay "
                                  f"(${annual / 12 + bonus / 12:,.0f}/month).")
        rows.append(dict(label=(e.label or "").strip(), pay_amount=amount, pay_basis=basis,
                         hours_per_week=float(e.hours_per_week), weeks_per_year=float(e.weeks_per_year),
                         annual_bonus=bonus, take_home_monthly=take_home))
    if other_monthly_income is None or other_monthly_income < 0:
        raise ValidationError("Other income can't be negative.")

    for pos, fields in enumerate(rows, start=1):
        pr.upsert_earner(db, user_id, portfolio_id, pos, **fields)
    if wanted == 1:
        pr.delete_earner(db, user_id, portfolio_id, 2)

    household = household_from_portfolio(_reload(db, user_id, portfolio_id))
    pr.upsert_income(db, user_id, portfolio_id,
                     gross_monthly_income=household.monthly_base_gross,
                     net_monthly_income=round(sum(e.take_home_monthly for e in household.earners), 2),
                     other_monthly_income=float(other_monthly_income),
                     annual_bonus=household.annual_bonus,
                     household_type=household_type)
    household.household_type = household_type
    household.other_monthly_income = float(other_monthly_income)
    return SaveResult(household, warnings)


def _reload(db: Session, user_id: int, portfolio_id: int):
    return pr.load_full_portfolio(db, user_id, portfolio_id)
