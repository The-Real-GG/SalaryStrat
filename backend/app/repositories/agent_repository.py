"""AI-assistant daily counters and consent (Step 11). Scoped by user_id; stores counts only, never text."""
from datetime import date, datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.analysis import AgentUsage
from backend.app.models.user import User


def today() -> date:
    return datetime.now(timezone.utc).date()


def used_today(db: Session, user_id: int, day: date | None = None) -> int:
    row = db.get(AgentUsage, (user_id, day or today()))
    return row.questions if row else 0


def used_by_everyone(db: Session, day: date | None = None) -> int:
    return int(db.scalar(select(func.coalesce(func.sum(AgentUsage.questions), 0)).where(AgentUsage.day == (day or today()))) or 0)


def reserve(db: Session, user_id: int, user_limit: int, global_limit: int, day: date | None = None) -> str | None:
    """Count one question if both limits allow it. Returns None on success, or "user" / "global" for the limit hit."""
    day = day or today()
    if used_today(db, user_id, day) >= user_limit:
        return "user"
    if used_by_everyone(db, day) >= global_limit:
        return "global"
    if db.get(AgentUsage, (user_id, day)) is None:
        try:
            with db.begin_nested():
                db.add(AgentUsage(user_id=user_id, day=day, questions=0, tokens=0))
                db.flush()
        except IntegrityError:                      # two tabs created it at the same moment: use the winner's row
            pass
    db.execute(update(AgentUsage).where(AgentUsage.user_id == user_id, AgentUsage.day == day)
               .values(questions=AgentUsage.questions + 1))
    db.flush()
    return None


def refund(db: Session, user_id: int, day: date | None = None) -> None:
    """Give back a question that never got an answer (the provider failed)."""
    day = day or today()
    db.execute(update(AgentUsage).where(AgentUsage.user_id == user_id, AgentUsage.day == day, AgentUsage.questions > 0)
               .values(questions=AgentUsage.questions - 1))
    db.flush()


def add_tokens(db: Session, user_id: int, tokens: int, day: date | None = None) -> None:
    if tokens > 0:
        db.execute(update(AgentUsage).where(AgentUsage.user_id == user_id, AgentUsage.day == (day or today()))
                   .values(tokens=AgentUsage.tokens + int(tokens)))
        db.flush()


def get_consent(db: Session, user_id: int) -> datetime | None:
    user = db.get(User, user_id)
    return user.agent_consent_at if user else None


def set_consent(db: Session, user_id: int, agreed: bool) -> None:
    user = db.get(User, user_id)
    if user is not None:
        user.agent_consent_at = datetime.now(timezone.utc) if agreed else None
        db.flush()
