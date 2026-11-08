"""
Turns the identity Streamlit gives us after Google login into a database user.

In a Streamlit page (Step 4):

    if not st.user.is_logged_in: ...show login button...
    with session_scope() as db:
        user, created = login_from_claims(db, st.user)

The function accepts st.user itself or a plain dict (which is what the tests use).
"""
from collections.abc import Mapping

from sqlalchemy.orm import Session

from backend.app.models.user import User
from backend.app.repositories import user_repository as users
from backend.app.repositories.errors import ValidationError


def _as_dict(claims) -> dict:
    if isinstance(claims, Mapping):
        return dict(claims)
    if hasattr(claims, "to_dict"):          # st.user
        return dict(claims.to_dict())
    raise ValidationError("Unrecognised sign-in information.")


def login_from_claims(db: Session, claims) -> tuple[User, bool]:
    """Create or refresh the user for a verified Google sign-in. Returns (user, created)."""
    data = _as_dict(claims)
    if data.get("is_logged_in") is False:
        raise ValidationError("You are not signed in.")
    if data.get("email_verified") is False:
        raise ValidationError("Your Google email address is not verified.")
    return users.get_or_create_from_oidc(
        db, sub=str(data.get("sub") or ""), email=str(data.get("email") or ""),
        name=data.get("name"), avatar_url=data.get("picture"), provider="google",
    )
