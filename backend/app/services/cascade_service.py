"""
Savings cascade for a saved plan (Step 8): gathers inputs from the plan, runs financial_engine/cascade.py.

Inputs come from three places and nothing is typed twice:
  * income (Step 6)   -> earners, pay, household type (dual = married filing jointly)
  * budget (Step 7)   -> how much is left each month to save
  * tax profile (new) -> state tax rate, HSA coverage, ages, workplace-plan details. Any value left blank is worked out
                         from the plan: ages from the account profile, match and 401(k) contributions from the
                         Investments tab and pre-tax contributions.
"""
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from backend.app.financial_engine import cascade as cas
from backend.app.financial_engine import tax
from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories.errors import ValidationError
from backend.app.services import budget_service, income_service

WORKPLACE_TYPES = {"401K", "ROTH_401K", "403B", "ROTH_403B", "457B"}
IRA_TYPES = {"TRADITIONAL_IRA", "ROTH_IRA"}
MAX_MONTHLY = 1_000_000.0


def _f(x) -> float:
    return float(x or 0)


@dataclass
class EarnerProfile:
    position: int
    name: str
    age: int | None
    has_plan: bool
    match_rate: float
    match_cap: float
    deferral_monthly: float
    auto: set[str] = field(default_factory=set)       # fields that were worked out from the plan, not typed


@dataclass
class ProfileView:
    tax_year_setting: int | None
    year: int
    year_note: str | None
    state_rate: float
    hsa_coverage: str
    earners: list[EarnerProfile]
    current_hsa_monthly: float
    current_ira_monthly: float
    other_pretax_annual: float


@dataclass
class CascadeView:
    household: income_service.HouseholdIncome
    profile: ProfileView
    result: cas.CascadeResult | None
    default_monthly: float                 # what the budget says can be saved
    monthly: float                         # what the cascade was run with
    status: str
    problem: str | None = None             # why there is no result (e.g. no income yet)
    notes: list[str] = field(default_factory=list)


def resolve_profile(plan, household: income_service.HouseholdIncome) -> ProfileView:
    tp = plan.tax_profile
    accounts = [a for a in plan.investment_accounts]
    workplace = [a for a in accounts if a.account_type in WORKPLACE_TYPES]
    pretax = [(c.category or "").lower() for c in plan.pre_tax_contributions]
    pre401 = sum(_f(c.monthly_amount) for c in plan.pre_tax_contributions if (c.category or "").lower() in ("401k", "457b"))
    pre_hsa = sum(_f(c.monthly_amount) for c in plan.pre_tax_contributions if (c.category or "").lower() == "hsa")
    pre_other = sum(_f(c.monthly_amount) for c in plan.pre_tax_contributions
                    if (c.category or "").lower() in ("fsa", "dependent_care_fsa", "commuter"))
    acct_def = sum(_f(a.monthly_contribution) for a in workplace)
    matching = [a for a in workplace if _f(a.employer_match_rate) > 0 and _f(a.employer_match_cap) > 0]
    best = max(matching, key=lambda a: _f(a.employer_match_rate) * _f(a.employer_match_cap), default=None)
    year_choice = tax.choose_year(tp.tax_year if tp else None)

    earners: list[EarnerProfile] = []
    for e in household.earners:
        i = e.position
        auto: set[str] = set()

        def pick(field_name, derived):
            v = getattr(tp, f"{field_name}_{i}", None) if tp else None
            if v is None:
                auto.add(field_name)
                return derived
            return v
        first = i == 1
        age = pick("age", plan.user.age if first and plan.user is not None else None)
        has_plan = pick("has_plan", bool(first and (workplace or pre401 > 0 or "401k" in pretax)))
        rate = pick("match_rate", _f(best.employer_match_rate) if first and best else 0.0)
        cap = pick("match_cap", _f(best.employer_match_cap) if first and best else 0.0)
        deferral = pick("deferral", max(pre401, acct_def) if first else 0.0)
        earners.append(EarnerProfile(i, e.display_name, None if age is None else int(age), bool(has_plan),
                                     float(rate), float(cap), float(deferral), auto))
    hsa_accounts = sum(_f(a.monthly_contribution) for a in accounts if a.account_type == "HSA")
    return ProfileView(tp.tax_year if tp else None, year_choice.year, year_choice.note,
                       _f(tp.state_tax_rate) if tp else 0.0, tp.hsa_coverage if tp else "none", earners,
                       max(pre_hsa, hsa_accounts), sum(_f(a.monthly_contribution) for a in accounts if a.account_type in IRA_TYPES),
                       pre_other * 12)


def cascade_from_portfolio(plan, monthly: float | None = None) -> CascadeView:
    household = income_service.household_from_portfolio(plan)
    profile = resolve_profile(plan, household)
    status = "married_joint" if household.household_type == "dual" else "single"
    budget = budget_service.budget_from_portfolio(plan).summary
    deferrals = sum(e.deferral_monthly for e in profile.earners) + profile.current_hsa_monthly
    # If take-home was typed in, it is already AFTER payroll deferrals, so those dollars are extra savings capacity.
    default = max(budget.leftover, 0.0) + (0.0 if household.uses_estimate else deferrals)
    default = round(default, 2)
    if monthly is not None:
        if isinstance(monthly, bool) or not isinstance(monthly, (int, float)) or monthly != monthly or monthly < 0 or monthly > MAX_MONTHLY:
            raise ValidationError("Enter a monthly savings amount of zero or more.")
    used = default if monthly is None else float(monthly)

    if not household.earners or household.annual_gross <= 0:
        return CascadeView(household, profile, None, default, used, status,
                           problem="Add your income on the My Portfolio page first. The cascade needs your pay to work out your tax bracket and limits.")
    earners = [cas.EarnerPlan(e.name, ep_gross, ep_base, e.age, e.has_plan, e.match_rate, e.match_cap, e.deferral_monthly)
               for e, ep_gross, ep_base in ((p, h.annual_gross_with_bonus, h.annual_base_gross)
                                            for p, h in zip(profile.earners, household.earners))]
    debts = [cas.DebtLine(d.name, _f(d.balance), _f(d.apr)) for d in plan.debts]
    result = cas.build_cascade(cas.CascadeInput(
        used, earners, status, profile.year, profile.state_rate, profile.hsa_coverage, profile.current_hsa_monthly,
        profile.current_ira_monthly, debts, profile.other_pretax_annual))
    notes = list(result.notes)
    if profile.year_note:
        notes.insert(0, profile.year_note)
    if household.household_type == "dual":
        notes.append("Two incomes are treated as a married couple filing jointly. Unmarried partners file separately: "
                     "use one plan each.")
    notes.append("Planning estimate only. It ignores itemised deductions, credits and state-specific rules, and is not tax advice.")
    return CascadeView(household, profile, result, default, used, status, notes=notes)


def get_cascade(db: Session, user_id: int, portfolio_id: int, monthly: float | None = None) -> CascadeView:
    return cascade_from_portfolio(pr.load_full_portfolio(db, user_id, portfolio_id), monthly)


def save_profile(db: Session, user_id: int, portfolio_id: int, /, **fields) -> None:
    """Store tax-profile inputs. Pass None for a per-earner field to go back to "work it out from my plan"."""
    pr.upsert_tax_profile(db, user_id, portfolio_id, **fields)
