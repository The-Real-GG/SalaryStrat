"""
Runs the financial engine for a signed-in user's portfolio and stores the result.

    result = run_analysis(db, user_id, portfolio_id)

Everything returned is plain, JSON-safe Python (no ORM objects, no infinity/NaN), so the
Streamlit pages can use it directly and it can be saved to the database as-is.
"""
import json
import logging
import math
from dataclasses import asdict, dataclass, field
from datetime import datetime

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.financial_engine.financial_health import calculate_financial_health
from backend.app.financial_engine.recommendations import generate_recommendations
from backend.app.repositories import analysis_repository as snapshots
from backend.app.repositories import portfolio_repository as portfolios
from backend.app.services import engine_adapter as adapter
from backend.app.services.errors import IncompleteProfileError

logger = logging.getLogger(__name__)

# Bump when engine scoring rules change, so cached snapshots are recomputed after a deploy.
ENGINE_VERSION = "2"


@dataclass
class AnalysisResult:
    portfolio_id: int
    composite_score: float
    grade: str
    primary_bottleneck: str
    sub_scores: dict
    unscored: dict                  # categories with no usable data, {category: reason}
    points_lost: dict               # composite points each scored category costs: {category: points}
    plan_summary: dict              # surplus, how much the action plan allocates, what is left unfunded
    domains: dict
    recommendations: list
    assumptions: list
    notes: list
    snapshot_id: int | None = None
    created_at: datetime | None = None
    reused: bool = False            # True when an identical, up-to-date analysis was already saved
    saved: bool = True              # False when the score was calculated but could not be stored in the history
    inputs: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def json_safe(value):
    """Recursively make a value storable as JSON: infinity/NaN (e.g. 'never pays off') become None."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    return value


def _build(stored: dict, recommendations: list, portfolio_id: int, *, snapshot_id=None, created_at=None,
           reused=False, saved=True, inputs=None) -> AnalysisResult:
    summary = stored.get("health_summary", {})
    return AnalysisResult(
        portfolio_id=portfolio_id,
        composite_score=summary.get("composite_score"),
        grade=summary.get("grade"),
        primary_bottleneck=summary.get("primary_bottleneck"),
        sub_scores=summary.get("sub_scores", {}),
        unscored=summary.get("unscored", {}),
        points_lost=summary.get("points_lost", {}),
        plan_summary=stored.get("plan_summary", {}),
        domains=stored.get("domain_analyses", {}),
        recommendations=recommendations or [],
        assumptions=stored.get("assumptions", []),
        notes=stored.get("notes", []),
        snapshot_id=snapshot_id, created_at=created_at, reused=reused, saved=saved,
        inputs=inputs or {},
    )


def _from_snapshot(snap, portfolio_id: int, reused: bool) -> AnalysisResult:
    return _build(snap.result_json or {}, snap.recommendations_json, portfolio_id, snapshot_id=snap.id,
                  created_at=snap.created_at, reused=reused, inputs=snap.input_json)


def run_analysis(db: Session, user_id: int, portfolio_id: int, *, force: bool = False) -> AnalysisResult:
    """
    Load the portfolio, run the engine, save a snapshot, return the result.
    If nothing changed since the last saved analysis (same inputs, same engine version) that
    saved result is returned instead, so merely reloading a page never piles up duplicate rows.
    Raises NotFoundError (not your portfolio) or IncompleteProfileError (missing required info).
    """
    portfolio = portfolios.load_full_portfolio(db, user_id, portfolio_id)     # ownership enforced here
    problems = adapter.readiness_problems(portfolio)
    if problems:
        raise IncompleteProfileError(problems)

    payload, notes = adapter.portfolio_to_engine_payload(portfolio)
    inputs = json_safe(payload)

    latest = snapshots.latest_snapshot(db, user_id, portfolio_id)
    if (latest is not None and not force and latest.input_json == inputs
            and (latest.result_json or {}).get("engine_version") == ENGINE_VERSION):
        return _from_snapshot(latest, portfolio_id, reused=True)

    report = calculate_financial_health(payload)
    plan = generate_recommendations(report)
    plan_summary = {k: v for k, v in plan.items() if k not in ("action_plan", "primary_bottleneck")}
    stored = json_safe({**report, "assumptions": adapter.ASSUMPTIONS, "notes": notes,
                        "plan_summary": plan_summary, "engine_version": ENGINE_VERSION})
    action_plan = json_safe(plan["action_plan"])
    summary = stored["health_summary"]

    try:
        with db.begin_nested():                      # a savepoint: a failed save leaves the rest of the session usable
            snap = snapshots.add_snapshot(
                db, user_id, portfolio_id,
                composite_score=summary["composite_score"], grade=summary["grade"],
                primary_bottleneck=summary["primary_bottleneck"],
                input_json=inputs, result_json=stored, recommendations_json=action_plan,
            )
    except SQLAlchemyError:
        # The score itself is fine; only remembering it in the history failed. Show the result anyway.
        logger.exception("Could not save the analysis snapshot for portfolio %s", portfolio_id)
        return _build(stored, action_plan, portfolio_id, saved=False, inputs=inputs)
    return _from_snapshot(snap, portfolio_id, reused=False)


def get_latest_analysis(db: Session, user_id: int, portfolio_id: int) -> AnalysisResult | None:
    """The most recent saved analysis (no recomputation), or None if never analysed."""
    snap = snapshots.latest_snapshot(db, user_id, portfolio_id)
    return _from_snapshot(snap, portfolio_id, reused=True) if snap else None


def get_score_history(db: Session, user_id: int, portfolio_id: int, limit: int = 30) -> list[dict]:
    """Oldest-to-newest [{created_at, composite_score, grade, primary_bottleneck}] for score-over-time charts."""
    rows = snapshots.list_snapshots(db, user_id, portfolio_id, limit=limit)
    return [{"created_at": r.created_at, "composite_score": r.composite_score, "grade": r.grade,
             "primary_bottleneck": r.primary_bottleneck} for r in reversed(rows)]


def get_overview(db: Session, user_id: int, portfolio_id: int) -> dict:
    """Net worth, totals and monthly surplus for the dashboard header."""
    return adapter.portfolio_overview(portfolios.load_full_portfolio(db, user_id, portfolio_id))
