"""
Score methods (Step 9): the SalaryStrat score, the Benchmark scorecard and the CFPB Financial Well-Being scale,
all computed from the same saved data, with a saved per-user choice of which one to show first.

  * salarystrat -> analysis_service (unchanged)
  * benchmark   -> financial_engine.verified_scores.score_benchmark, saved as snapshots with method='benchmark'
  * cfpb        -> a questionnaire the person answers; saved in wellbeing_responses (the score needs their own answers,
                   so it can't be worked out from the plan)
Histories are kept per method and never mixed.
"""
from dataclasses import dataclass

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.financial_engine import verified_scores as V
from backend.app.models import choices as C
from backend.app.repositories import analysis_repository as snapshots
from backend.app.repositories import portfolio_repository as portfolios
from backend.app.repositories import user_repository as users
from backend.app.repositories import wellbeing_repository as wellbeing
from backend.app.repositories.errors import ValidationError
from backend.app.services import budget_service, engine_adapter

BENCHMARK_VERSION = "1"
METHOD_LABELS = dict(C.SCORE_METHOD_CHOICES)
RETIREMENT_TYPES = engine_adapter.RETIREMENT_TYPES


def _f(x) -> float:
    return float(x or 0.0)


# --------------------------------------------------------------------------------- preference
def get_preferred(db: Session, user_id: int) -> str:
    return users.get_user(db, user_id).preferred_score or "salarystrat"


def set_preferred(db: Session, user_id: int, method: str) -> str:
    return users.set_preferred_score(db, user_id, method).preferred_score


# --------------------------------------------------------------------------------- benchmark
def benchmark_inputs(plan) -> dict:
    """Plain numbers the scorecard needs, read from a loaded plan. None = not entered (becomes 'unscored')."""
    payload, _ = engine_adapter.portfolio_to_engine_payload(plan)
    income = plan.income
    gross = payload["annual_gross_income"] if income and payload["annual_gross_income"] > 0 else None
    age = int(plan.user.age) if plan.user is not None and plan.user.age else None
    essential = payload["essential_monthly_expenses"] or None

    cash = list(plan.cash_accounts)
    liquid = sum(_f(c.balance) for c in cash) if cash else None

    mortgage = sum(_f(d.minimum_payment) for d in plan.debts if d.debt_type == "mortgage")
    other_debt = sum(_f(d.minimum_payment) for d in plan.debts if d.debt_type != "mortgage")
    housing_lines = budget_service.budget_from_portfolio(plan).summary.by_category.get("housing", 0.0)
    housing = housing_lines + mortgage if (housing_lines + mortgage) > 0 else None

    retirement = [a for a in plan.investment_accounts if a.account_type in RETIREMENT_TYPES]
    pretax_ret = sum(_f(c.monthly_amount) for c in plan.pre_tax_contributions
                     if engine_adapter._pre_tax_category(c.category) == "401K")
    contrib = balance = None
    if retirement or pretax_ret > 0:
        deposits = sum(_f(a.monthly_contribution) for a in retirement)
        mine = max(deposits, pretax_ret)
        match = 0.0
        salary_monthly = (gross or 0.0) / 12
        for a in retirement:
            rate, cap = _f(a.employer_match_rate), _f(a.employer_match_cap)
            if rate > 0 and cap > 0:
                match += rate * min(_f(a.monthly_contribution) or pretax_ret, cap * salary_monthly)
        contrib = round(mine + match, 2)
        balance = round(sum(_f(a.balance) for a in retirement), 2)
    return {"annual_gross": gross, "age": age, "essential_monthly": essential, "liquid_savings": liquid,
            "housing_monthly": housing, "other_debt_payments_monthly": other_debt if housing is not None else None,
            "retirement_contrib_monthly": contrib, "retirement_balance": balance}


def benchmark_from_portfolio(plan) -> tuple[V.BenchmarkResult, dict]:
    inputs = benchmark_inputs(plan)
    return V.score_benchmark(inputs), inputs


def _benchmark_dict(result: V.BenchmarkResult) -> dict:
    return {"score": result.score, "grade": result.grade, "unscored": result.unscored,
            "ratios": [r.__dict__ for r in result.ratios], "version": BENCHMARK_VERSION}


def run_benchmark(db: Session, user_id: int, portfolio_id: int) -> dict:
    """Score the plan with the benchmark scorecard and remember it (once per change) in the benchmark history."""
    plan = portfolios.load_full_portfolio(db, user_id, portfolio_id)
    result, inputs = benchmark_from_portfolio(plan)
    stored = _benchmark_dict(result)
    latest = snapshots.latest_snapshot(db, user_id, portfolio_id, method="benchmark")
    saved = True
    if result.score is not None and not (latest is not None and latest.input_json == inputs
                                         and (latest.result_json or {}).get("version") == BENCHMARK_VERSION):
        try:
            with db.begin_nested():
                snapshots.add_snapshot(db, user_id, portfolio_id, composite_score=result.score, grade=result.grade,
                                       input_json=inputs, result_json=stored, method="benchmark")
        except SQLAlchemyError:
            saved = False
    return {**stored, "inputs": inputs, "saved": saved}


def benchmark_history(db: Session, user_id: int, portfolio_id: int, limit: int = 30) -> list[dict]:
    rows = snapshots.list_snapshots(db, user_id, portfolio_id, limit=limit, method="benchmark")
    return [{"created_at": r.created_at, "composite_score": r.composite_score, "grade": r.grade}
            for r in reversed(rows)]


# ------------------------------------------------------------------------------------- CFPB
def save_wellbeing(db: Session, user_id: int, choices: list[int]) -> dict:
    """Score a completed questionnaire (10 answer positions) and save it. Age comes from the person's account."""
    user = users.get_user(db, user_id)
    try:
        result = V.score_cfpb(list(choices), int(user.age) if user.age else None)
    except V.ScoreError as exc:
        raise ValidationError(str(exc)) from None
    row = wellbeing.add_response(db, user_id, answers=list(choices), age_group=result.age_group,
                                 total=result.total, score=result.score)
    return {"id": row.id, "score": result.score, "total": result.total, "age_group": result.age_group,
            "created_at": row.created_at}


def wellbeing_history(db: Session, user_id: int, limit: int = 30) -> list[dict]:
    """Oldest first."""
    rows = wellbeing.list_responses(db, user_id, limit)
    return [{"created_at": r.created_at, "composite_score": float(r.score), "total": r.total, "age_group": r.age_group,
             "answers": list(r.answers)} for r in reversed(rows)]


# ------------------------------------------------------------------------------- comparison
THEMES = [("Emergency savings", "emergency", ["emergency"]),
          ("Debt load", "debt", ["housing", "debt"]),
          ("Retirement", "retirement", ["retire_rate", "retire_multiple"])]


@dataclass
class ComparisonRow:
    theme: str
    salarystrat: float | None
    benchmark: float | None
    verdict: str            # agree | differ | one-sided

    @property
    def note(self) -> str:
        return {"agree": "Both methods see it the same way.",
                "differ": "The methods disagree. Compare the target each one uses below.",
                "one-sided": "Only one method has enough data to score this."}[self.verdict]


def compare(salarystrat_sub_scores: dict | None, benchmark: V.BenchmarkResult | dict | None) -> list[ComparisonRow]:
    """Theme by theme: do the SalaryStrat score and the benchmark scorecard land in the same band?"""
    ratios = {}
    if benchmark is not None:
        items = benchmark.ratios if hasattr(benchmark, "ratios") else benchmark["ratios"]
        for r in items:
            ratios[r.key if hasattr(r, "key") else r["key"]] = r.score if hasattr(r, "score") else r["score"]
    subs = salarystrat_sub_scores or {}
    rows = []
    for label, sub_key, keys in THEMES:
        mine = subs.get(sub_key)
        theirs_all = [ratios[k] for k in keys if ratios.get(k) is not None]
        theirs = round(sum(theirs_all) / len(theirs_all), 1) if theirs_all else None
        if mine is None or theirs is None:
            verdict = "one-sided"
        else:
            verdict = "agree" if V.band(mine) == V.band(theirs) else "differ"
        rows.append(ComparisonRow(label, None if mine is None else round(float(mine), 1), theirs, verdict))
    return rows
