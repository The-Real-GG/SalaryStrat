"""
Budget service (Step 7): fixed and flexible expenses, needs/wants/savings split, lifestyle budget.

Data flow (same idea as Step 6's income):
  expense_items (what the user lists)  --recompute_expense_totals-->  Expenses.housing ... Expenses.other
The engine adapter keeps reading those ten totals, so nothing downstream changed. Plans saved before Step 7
only have the totals; `get_budget` presents them as line items (and the first save stores them properly).
"""
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories.errors import ValidationError
from backend.app.services import budget as B
from backend.app.services import income_service
from backend.app.services.portfolio_service import SyncResult, sync_items

EXPENSE_FIELDS = tuple(B.CATEGORY_DEFAULTS)


@dataclass
class LegacyItem:
    """A budget line built from a pre-Step-7 category total; same attributes as a stored ExpenseItem."""
    name: str
    category: str
    bucket: str
    kind: str
    amount: float
    frequency: str = "monthly"
    id: int | None = None


@dataclass
class BudgetView:
    items: list                                  # stored ExpenseItem rows, or LegacyItem rows
    summary: B.BudgetSummary
    take_home_estimated: bool = False
    from_legacy_totals: bool = False
    essential_override: float | None = None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Plain data for the cached dashboard payload."""
        s = self.summary
        return {"take_home": s.take_home, "needs": s.needs, "wants": s.wants, "leftover": s.leftover,
                "lifestyle_budget": s.lifestyle_budget, "wants_headroom": s.wants_headroom,
                "overspent": s.overspent, "has_income": s.has_income, "has_items": bool(self.items) or s.debt_minimums > 0,
                "take_home_estimated": self.take_home_estimated,
                "buckets": [{"key": b.key, "label": b.label, "amount": b.amount, "share": b.share,
                             "target_share": b.target_share, "target_amount": b.target_amount, "gap": b.gap,
                             "status": b.status} for b in s.buckets],
                "observations": B.observations(s)}


def _f(x) -> float:
    return float(x or 0.0)


def targets_of(expenses) -> B.Targets:
    if expenses is None:
        return B.DEFAULT_TARGETS
    return B.Targets(_f(expenses.target_needs_pct), _f(expenses.target_wants_pct), _f(expenses.target_savings_pct))


def _legacy_items(expenses) -> list[LegacyItem]:
    if expenses is None:
        return []
    out = []
    for category in EXPENSE_FIELDS:
        amount = _f(getattr(expenses, category))
        if amount > 0:
            bucket, kind = B.CATEGORY_DEFAULTS[category]
            out.append(LegacyItem(B.CATEGORY_NAMES[category], category, bucket, kind, amount))
    return out


def budget_from_portfolio(plan) -> BudgetView:
    """Build the budget from an already-loaded portfolio (no queries)."""
    items = list(plan.expense_items)
    legacy = False
    if not items:
        items = _legacy_items(plan.expenses)
        legacy = bool(items)
    lines = [B.Line(i.name, i.category, i.bucket, i.kind, B.monthly_amount(i.amount, i.frequency)) for i in items]
    household = income_service.household_from_portfolio(plan)
    debt_minimums = sum(_f(d.minimum_payment) for d in plan.debts)
    planned = sum(_f(a.monthly_contribution) for a in plan.cash_accounts) + \
        sum(_f(a.monthly_contribution) for a in plan.investment_accounts)
    summary = B.summarize(lines, debt_minimums, household.monthly_take_home, targets_of(plan.expenses), planned)
    override = _f(plan.expenses.essential_monthly) if plan.expenses and plan.expenses.essential_monthly is not None else None
    notes = []
    if override is not None:
        notes.append(f"You've set essential expenses to ${override:,.0f} manually, so your score uses that figure "
                     f"instead of the ${summary.needs:,.0f} of needs listed here.")
    return BudgetView(items, summary, household.uses_estimate, legacy, override, notes)


def get_budget(db: Session, user_id: int, portfolio_id: int) -> BudgetView:
    return budget_from_portfolio(pr.load_full_portfolio(db, user_id, portfolio_id))


# ----------------------------------------------------------------------------- writing
def recompute_expense_totals(db: Session, user_id: int, portfolio_id: int) -> dict[str, float]:
    """Rewrite the ten category totals on Expenses from the line items. Leaves the essential override alone."""
    totals = {c: 0.0 for c in EXPENSE_FIELDS}
    for item in pr.list_items(db, user_id, portfolio_id, "expense_item"):
        totals[item.category] += B.monthly_amount(item.amount, item.frequency)
    totals = {c: round(v, 2) for c, v in totals.items()}
    pr.upsert_expenses(db, user_id, portfolio_id, **totals)
    return totals


def add_expense_item(db: Session, user_id: int, portfolio_id: int, **fields) -> SyncResult:
    pr.add_item(db, user_id, portfolio_id, "expense_item", **fields)
    recompute_expense_totals(db, user_id, portfolio_id)
    return SyncResult(added=1)


def sync_expense_items(db: Session, user_id: int, portfolio_id: int, rows) -> SyncResult:
    result = sync_items(db, user_id, portfolio_id, "expense_item", rows)
    recompute_expense_totals(db, user_id, portfolio_id)
    return result


def save_targets(db: Session, user_id: int, portfolio_id: int, *, needs_pct: float, wants_pct: float,
                 savings_pct: float) -> str:
    """Targets arrive as percentages (50, 30, 20)."""
    try:
        t = B.check_targets(needs_pct / 100, wants_pct / 100, savings_pct / 100)
    except (ValueError, TypeError) as exc:
        raise ValidationError(str(exc)) from None
    pr.upsert_expenses(db, user_id, portfolio_id, target_needs_pct=t.needs, target_wants_pct=t.wants,
                       target_savings_pct=t.savings)
    return "Saved your targets."


def save_essential_override(db: Session, user_id: int, portfolio_id: int, amount: float | None) -> None:
    pr.upsert_expenses(db, user_id, portfolio_id, essential_monthly=amount or None)
