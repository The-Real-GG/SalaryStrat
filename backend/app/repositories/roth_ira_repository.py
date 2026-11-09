"""Persistence for the Roth/Traditional IRA tool. Every call is scoped to `user_id`."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.roth_ira import RothIRAAccount
from backend.app.repositories.errors import NotFoundError, ValidationError
from backend.app.repositories.validation import clean_fields

MAX_IRAS_PER_USER = 10


def list_iras(db: Session, user_id: int) -> list[RothIRAAccount]:
    return list(db.scalars(select(RothIRAAccount).where(RothIRAAccount.user_id == user_id)
                           .order_by(RothIRAAccount.id)))


def get_ira(db: Session, user_id: int, ira_id: int) -> RothIRAAccount:
    row = db.scalar(select(RothIRAAccount).where(RothIRAAccount.id == ira_id,
                                                 RothIRAAccount.user_id == user_id))
    if row is None:
        raise NotFoundError("IRA account not found.")
    return row


def _check_dates(owner_birthdate: date, open_date: date) -> None:
    today = date.today()
    if owner_birthdate >= today:
        raise ValidationError("Birthdate must be in the past.")
    if open_date > today:
        raise ValidationError("Account open date cannot be in the future.")
    if open_date < owner_birthdate:
        raise ValidationError("Account cannot be opened before the owner was born.")


def create_ira(db: Session, user_id: int, /, **fields) -> RothIRAAccount:
    if len(list_iras(db, user_id)) >= MAX_IRAS_PER_USER:
        raise ValidationError(f"You can track at most {MAX_IRAS_PER_USER} IRA accounts.")
    cleaned = clean_fields(RothIRAAccount, fields, partial=False)
    _check_dates(cleaned["owner_birthdate"], cleaned["open_date"])
    row = RothIRAAccount(user_id=user_id, **cleaned)
    db.add(row)
    db.flush()
    return row


def update_ira(db: Session, user_id: int, ira_id: int, /, **fields) -> RothIRAAccount:
    row = get_ira(db, user_id, ira_id)
    cleaned = clean_fields(RothIRAAccount, fields)
    _check_dates(cleaned.get("owner_birthdate", row.owner_birthdate), cleaned.get("open_date", row.open_date))
    for key, value in cleaned.items():
        setattr(row, key, value)
    db.flush()
    return row


def delete_ira(db: Session, user_id: int, ira_id: int) -> None:
    db.delete(get_ira(db, user_id, ira_id))
    db.flush()


def set_contribution_totals(db: Session, user_id: int, ira_id: int, *, contributions_balance: float,
                            ytd_contributions: float, ytd_year: int) -> RothIRAAccount:
    """
    Internal use by ira_service.record_contribution. The totals are protected from ordinary edits
    (clean_fields blocks them), so this is the one place they can be written.
    """
    if min(contributions_balance, ytd_contributions) < 0:
        raise ValidationError("Contribution totals cannot be negative.")
    row = get_ira(db, user_id, ira_id)
    row.contributions_balance = round(float(contributions_balance), 2)
    row.ytd_contributions = round(float(ytd_contributions), 2)
    row.ytd_year = int(ytd_year)
    db.flush()
    return row
