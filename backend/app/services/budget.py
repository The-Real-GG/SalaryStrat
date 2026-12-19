"""
Budget arithmetic (Step 7). Pure Python: no database, no Streamlit.

The model, in plain words
  * Every spending line is a NEED or a WANT, and FIXED (same every month) or FLEXIBLE (varies, you control it).
  * Debt minimum payments count as needs; they are not typed in here (they come from the Debts tab).
  * Take-home pay is split three ways: needs, wants and savings. "Savings" is whatever is left after needs and
    wants: money saved, invested, used to pay debt down faster, or simply not yet assigned.
  * The user sets a target split (default 50 / 30 / 20). Each bucket is compared with its target.
  * "Lifestyle budget" = take-home - needs - the savings target: what can go to wants while still saving enough.
"""
from dataclasses import dataclass, field

FREQUENCIES_PER_YEAR = {"weekly": 52, "biweekly": 26, "monthly": 12, "quarterly": 4, "semiannual": 2, "annual": 1}

# The engine has always treated these six categories as essential; migration 0005 and the defaults below keep that.
NEED_CATEGORIES = ("housing", "transportation", "food", "utilities", "insurance", "healthcare")
CATEGORY_DEFAULTS = {   # category -> (bucket, kind)
    "housing": ("need", "fixed"), "transportation": ("need", "flexible"), "food": ("need", "flexible"),
    "utilities": ("need", "fixed"), "insurance": ("need", "fixed"), "healthcare": ("need", "flexible"),
    "education": ("want", "fixed"), "entertainment": ("want", "flexible"), "subscriptions": ("want", "fixed"),
    "other": ("want", "flexible"),
}
CATEGORY_NAMES = {"housing": "Housing", "transportation": "Transportation", "food": "Food & groceries",
                  "utilities": "Utilities & phone", "insurance": "Insurance premiums",
                  "healthcare": "Healthcare out-of-pocket", "education": "Education & childcare",
                  "entertainment": "Entertainment & dining out", "subscriptions": "Subscriptions", "other": "Everything else"}
TOLERANCE = 0.005          # half a percentage point either way still counts as on target


def monthly_amount(amount: float, frequency: str) -> float:
    try:
        per_year = FREQUENCIES_PER_YEAR[frequency]
    except KeyError:
        raise ValueError(f"unknown frequency {frequency!r}")
    return round(float(amount) * per_year / 12, 2)


@dataclass(frozen=True)
class Targets:
    needs: float = 0.50
    wants: float = 0.30
    savings: float = 0.20


DEFAULT_TARGETS = Targets()


def check_targets(needs: float, wants: float, savings: float) -> Targets:
    """Targets as fractions that must each be 0-1 and add up to 1 (within rounding). Raises ValueError."""
    parts = (needs, wants, savings)
    if any(p is None or p < 0 or p > 1 for p in parts):
        raise ValueError("Each share must be between 0% and 100%.")
    if abs(sum(parts) - 1) > 0.0005:
        raise ValueError(f"The three shares must add up to 100% (they add up to {sum(parts) * 100:.1f}%).")
    return Targets(round(needs, 4), round(wants, 4), round(savings, 4))


@dataclass
class Line:
    name: str
    category: str
    bucket: str            # need | want
    kind: str              # fixed | flexible
    monthly: float


@dataclass
class BucketResult:
    key: str               # needs | wants | savings
    label: str
    amount: float
    share: float | None    # fraction of take-home; None when there is no income to compare with
    target_share: float
    target_amount: float
    gap: float             # actual - target in dollars (positive = more than the target)
    status: str            # ok | over | short | no_income


@dataclass
class BudgetSummary:
    take_home: float
    needs_items: float
    debt_minimums: float
    needs: float
    wants: float
    leftover: float                      # what remains for saving (negative = overspending)
    fixed: float
    flexible: float
    fixed_share: float | None
    planned_savings: float               # recurring deposits already set up on the Cash and Investments tabs
    lifestyle_budget: float              # take-home - needs - savings target, never below 0
    wants_headroom: float                # lifestyle budget - wants (negative = over it)
    buckets: list[BucketResult] = field(default_factory=list)
    by_category: dict[str, float] = field(default_factory=dict)
    targets: Targets = DEFAULT_TARGETS

    @property
    def overspent(self) -> bool:
        return self.leftover < 0

    @property
    def has_income(self) -> bool:
        return self.take_home > 0

    def bucket(self, key: str) -> BucketResult:
        return next(b for b in self.buckets if b.key == key)


def summarize(lines: list[Line], debt_minimums: float, take_home: float, targets: Targets = DEFAULT_TARGETS,
              planned_savings: float = 0.0) -> BudgetSummary:
    take_home = max(float(take_home or 0), 0.0)
    debt_minimums = max(float(debt_minimums or 0), 0.0)
    needs_items = round(sum(l.monthly for l in lines if l.bucket == "need"), 2)
    wants = round(sum(l.monthly for l in lines if l.bucket == "want"), 2)
    needs = round(needs_items + debt_minimums, 2)
    fixed = round(sum(l.monthly for l in lines if l.kind == "fixed") + debt_minimums, 2)
    flexible = round(sum(l.monthly for l in lines if l.kind == "flexible"), 2)
    leftover = round(take_home - needs - wants, 2)
    by_category: dict[str, float] = {}
    for l in lines:
        by_category[l.category] = round(by_category.get(l.category, 0.0) + l.monthly, 2)
    lifestyle = round(max(take_home - needs - take_home * targets.savings, 0.0), 2)

    def bucket(key, label, amount, target_share):
        share = amount / take_home if take_home > 0 else None
        target_amount = round(take_home * target_share, 2)
        if share is None:
            status = "no_income"
        elif key == "savings":
            status = "short" if share < target_share - TOLERANCE else "ok"
        else:
            status = "over" if share > target_share + TOLERANCE else "ok"
        return BucketResult(key, label, round(amount, 2), share, target_share, target_amount,
                            round(amount - target_amount, 2), status)

    return BudgetSummary(
        take_home=round(take_home, 2), needs_items=needs_items, debt_minimums=round(debt_minimums, 2), needs=needs,
        wants=wants, leftover=leftover, fixed=fixed, flexible=flexible,
        fixed_share=(fixed / take_home) if take_home > 0 else None, planned_savings=round(float(planned_savings or 0), 2),
        lifestyle_budget=lifestyle, wants_headroom=round(lifestyle - wants, 2),
        buckets=[bucket("needs", "Needs", needs, targets.needs), bucket("wants", "Wants", wants, targets.wants),
                 bucket("savings", "Savings", max(leftover, 0.0), targets.savings)],
        by_category=by_category, targets=targets)


def _d(x: float) -> str:
    return f"${abs(x):,.0f}"


def _p(x: float) -> str:
    return f"{x * 100:.0f}%"


def observations(s: BudgetSummary) -> list[str]:
    """Plain-language takeaways for the Budget tab and the Dashboard."""
    if not s.has_income:
        return ["Add your income on the Income tab to see how your spending compares with your targets."]
    out = []
    if s.overspent:
        out.append(f"You're spending {_d(s.leftover)} a month more than you take home. Something has to give, "
                   "or the shortfall is coming from savings or credit.")
    needs, wants, savings = s.bucket("needs"), s.bucket("wants"), s.bucket("savings")
    if needs.status == "over":
        out.append(f"Needs take {_p(needs.share)} of your take-home pay (target {_p(needs.target_share)}), "
                   f"{_d(needs.gap)} a month above target.")
    if s.fixed_share is not None and s.fixed_share > 0.65:
        out.append(f"Fixed costs, including debt minimums, take {_p(s.fixed_share)} of take-home pay. "
                   "That leaves little room to adjust from month to month.")
    if wants.status == "over":
        out.append(f"Wants take {_p(wants.share)} (target {_p(wants.target_share)}), {_d(wants.gap)} a month above target.")
    if not s.overspent:
        if savings.status == "short":
            out.append(f"After needs and wants you have {_d(savings.amount)} left ({_p(savings.share)}), "
                       f"{_d(savings.gap)} short of your {_p(savings.target_share)} savings target.")
        else:
            out.append(f"After needs and wants you have {_d(savings.amount)} left ({_p(savings.share)}), "
                       f"which meets your {_p(savings.target_share)} savings target.")
    if s.lifestyle_budget > 0 and not s.overspent:
        room = "under" if s.wants_headroom >= 0 else "over"
        out.append(f"Your lifestyle budget is {_d(s.lifestyle_budget)} a month: what you can spend on wants and still "
                   f"hit your savings target. You're {_d(s.wants_headroom)} {room} it.")
    return out
