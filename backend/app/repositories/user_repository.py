"""User persistence. Identity comes from Google (st.login); there are no passwords."""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.user import User
from backend.app.repositories.errors import ConflictError, NotFoundError, ValidationError
from backend.app.repositories.validation import clean_fields

PROFILE_FIELDS = {"name", "age", "gender", "phone", "address", "city", "state", "zip_code"}


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise NotFoundError("User not found.")
    return user


def get_user_by_auth(db: Session, provider: str, sub: str) -> User | None:
    return db.scalar(select(User).where(User.auth_provider == provider, User.auth_sub == sub))


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.strip().lower()))


def get_or_create_from_oidc(db: Session, *, sub: str, email: str, name: str | None = None,
                            avatar_url: str | None = None, provider: str = "google") -> tuple[User, bool]:
    """
    Called once per login with the verified claims from `st.user`.
    Returns (user, created). Finds the user by (provider, sub); refreshes their email/name/avatar
    from Google; creates the row on first login.
    """
    if not sub or not email:
        raise ValidationError("Sign-in did not provide an account id and email.")
    if provider != "google":
        raise ValidationError("Unsupported sign-in provider.")
    email = email.strip().lower()
    now = datetime.now(timezone.utc)

    user = get_user_by_auth(db, provider, sub)
    if user is not None:
        if not user.is_active:
            raise NotFoundError("This account has been deactivated.")
        user.email, user.last_login_at = email, now
        if name:
            user.name = name
        if avatar_url:
            user.avatar_url = avatar_url
        db.flush()
        return user, False

    other = get_user_by_email(db, email)
    if other is not None:
        raise ConflictError("That email is already linked to a different sign-in account.")

    user = User(auth_provider=provider, auth_sub=sub, email=email, name=name,
                avatar_url=avatar_url, last_login_at=now)
    try:
        with db.begin_nested():          # savepoint, so a race doesn't poison the outer transaction
            db.add(user)
            db.flush()
    except IntegrityError:                # two tabs logged in at the same instant
        existing = get_user_by_auth(db, provider, sub)
        if existing is None:
            raise ConflictError("Could not create the account.")
        return existing, False
    return user, True


def update_profile(db: Session, user_id: int, /, **fields) -> User:
    user = get_user(db, user_id)
    cleaned = clean_fields(User, fields, only=PROFILE_FIELDS)
    age = cleaned.get("age")
    if age is not None and not 0 < age < 121:
        raise ValidationError("Age must be between 1 and 120.")
    for key, value in cleaned.items():
        setattr(user, key, value)
    db.flush()
    return user


def delete_user(db: Session, user_id: int) -> None:
    """Permanently deletes the user and (via cascade) all of their financial data."""
    db.delete(get_user(db, user_id))
    db.flush()

def set_preferred_score(db: Session, user_id: int, method: str) -> User:
    """Which score the dashboard shows first (Step 9). Not part of the editable profile."""
    from backend.app.models import types as T
    if method not in T.SCORE_METHODS:
        raise ValidationError(f"Score method must be one of: {', '.join(sorted(T.SCORE_METHODS))}.")
    user = get_user(db, user_id)
    user.preferred_score = method
    db.flush()
    return user
