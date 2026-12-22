"""Saved engine runs (score history). Every call is scoped to `user_id`."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.analysis import AnalysisSnapshot
from backend.app.repositories.errors import ValidationError
from backend.app.repositories.portfolio_repository import get_portfolio

KEEP_PER_PORTFOLIO = 100   # oldest snapshots beyond this are pruned (per method)
METHODS = ("salarystrat", "benchmark")


def add_snapshot(db: Session, user_id: int, portfolio_id: int, *, composite_score: float | None = None,
                 grade: str | None = None, primary_bottleneck: str | None = None,
                 input_json: dict | None = None, result_json: dict | None = None,
                 recommendations_json: list | None = None,
                 method: str = "salarystrat") -> AnalysisSnapshot:
    get_portfolio(db, user_id, portfolio_id)          # ownership check
    if method not in METHODS:
        raise ValidationError(f"Unknown score method '{method}'.")
    snap = AnalysisSnapshot(portfolio_id=portfolio_id, method=method, composite_score=composite_score, grade=grade,
                            primary_bottleneck=primary_bottleneck, input_json=input_json,
                            result_json=result_json, recommendations_json=recommendations_json)
    db.add(snap)
    db.flush()
    old = db.scalars(select(AnalysisSnapshot).where(AnalysisSnapshot.portfolio_id == portfolio_id,
                                                    AnalysisSnapshot.method == method)
                     .order_by(AnalysisSnapshot.created_at.desc(), AnalysisSnapshot.id.desc())
                     .offset(KEEP_PER_PORTFOLIO)).all()
    for row in old:
        db.delete(row)
    db.flush()
    return snap


def list_snapshots(db: Session, user_id: int, portfolio_id: int, limit: int = 20,
                   method: str = "salarystrat") -> list[AnalysisSnapshot]:
    get_portfolio(db, user_id, portfolio_id)
    return list(db.scalars(select(AnalysisSnapshot).where(AnalysisSnapshot.portfolio_id == portfolio_id,
                                                          AnalysisSnapshot.method == method)
                           .order_by(AnalysisSnapshot.created_at.desc(), AnalysisSnapshot.id.desc())
                           .limit(max(1, min(limit, KEEP_PER_PORTFOLIO)))))


def latest_snapshot(db: Session, user_id: int, portfolio_id: int, method: str = "salarystrat") -> AnalysisSnapshot | None:
    rows = list_snapshots(db, user_id, portfolio_id, limit=1, method=method)
    return rows[0] if rows else None