"""Saved CFPB well-being questionnaires (Step 9). Scoped by user_id."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.analysis import WellbeingResponse

KEEP_PER_USER = 50


def add_response(db: Session, user_id: int, *, answers: list[int], age_group: str, total: int, score: int) -> WellbeingResponse:
    row = WellbeingResponse(user_id=user_id, answers=list(answers), age_group=age_group, total=total, score=score)
    db.add(row)
    db.flush()
    for old in db.scalars(select(WellbeingResponse).where(WellbeingResponse.user_id == user_id)
                          .order_by(WellbeingResponse.created_at.desc(), WellbeingResponse.id.desc()).offset(KEEP_PER_USER)).all():
        db.delete(old)
    db.flush()
    return row


def list_responses(db: Session, user_id: int, limit: int = 30) -> list[WellbeingResponse]:
    """Newest first."""
    return list(db.scalars(select(WellbeingResponse).where(WellbeingResponse.user_id == user_id)
                           .order_by(WellbeingResponse.created_at.desc(), WellbeingResponse.id.desc())
                           .limit(max(1, min(limit, KEEP_PER_USER)))))
