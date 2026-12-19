"""Personal saved links (Step 8). Every query is scoped by user_id; another user's link looks like 'not found'."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models.portfolio import ResourceLink
from backend.app.repositories.errors import NotFoundError, ValidationError
from backend.app.repositories.validation import clean_fields

MAX_LINKS_PER_USER = 100


def list_links(db: Session, user_id: int) -> list[ResourceLink]:
    return list(db.scalars(select(ResourceLink).where(ResourceLink.user_id == user_id)
                           .order_by(ResourceLink.category, func.lower(ResourceLink.name), ResourceLink.id)))


def count_links(db: Session, user_id: int) -> int:
    return db.scalar(select(func.count()).select_from(ResourceLink).where(ResourceLink.user_id == user_id)) or 0


def get_link(db: Session, user_id: int, link_id: int) -> ResourceLink:
    row = db.scalar(select(ResourceLink).where(ResourceLink.id == link_id, ResourceLink.user_id == user_id))
    if row is None:
        raise NotFoundError("Link not found.")
    return row


def add_link(db: Session, user_id: int, /, **fields) -> ResourceLink:
    cleaned = clean_fields(ResourceLink, fields, partial=False)
    if count_links(db, user_id) >= MAX_LINKS_PER_USER:
        raise ValidationError(f"You can save up to {MAX_LINKS_PER_USER} links. Delete one to add another.")
    row = ResourceLink(user_id=user_id, **cleaned)
    db.add(row)
    db.flush()
    return row


def update_link(db: Session, user_id: int, link_id: int, /, **fields) -> ResourceLink:
    row = get_link(db, user_id, link_id)
    for key, value in clean_fields(ResourceLink, fields).items():
        setattr(row, key, value)
    db.flush()
    return row


def delete_link(db: Session, user_id: int, link_id: int) -> None:
    db.delete(get_link(db, user_id, link_id))
    db.flush()
