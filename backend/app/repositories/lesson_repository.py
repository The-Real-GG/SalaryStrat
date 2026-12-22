"""Lesson progress (Step 14). Scoped by user_id."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.analysis import LessonProgress
from backend.app.models.user import utcnow


def get_all(db: Session, user_id: int) -> dict[str, LessonProgress]:
    rows = db.scalars(select(LessonProgress).where(LessonProgress.user_id == user_id)).all()
    return {r.lesson_id: r for r in rows}


def record(db: Session, user_id: int, lesson_id: str, *, score: int, xp_if_new: int) -> tuple[LessonProgress, bool]:
    """Save a finished attempt. XP is earned once per lesson; later attempts only raise the best score. Returns (row, is_first)."""
    row = db.get(LessonProgress, (user_id, lesson_id))
    if row is None:
        row = LessonProgress(user_id=user_id, lesson_id=lesson_id, best_score=score, attempts=1, xp=xp_if_new, completed_at=utcnow())
        db.add(row)
        first = True
    else:
        row.attempts += 1
        row.best_score = max(row.best_score, score)
        first = False
    db.flush()
    return row, first


def reset_all(db: Session, user_id: int) -> int:
    rows = db.scalars(select(LessonProgress).where(LessonProgress.user_id == user_id)).all()
    for r in rows:
        db.delete(r)
    db.flush()
    return len(rows)
