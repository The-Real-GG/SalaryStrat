import pytest

from backend.app.repositories.errors import ValidationError
from backend.app.services.auth_service import login_from_claims

GOOGLE = {"is_logged_in": True, "sub": "1234567890", "email": "Sam@Example.com", "email_verified": True,
          "name": "Sam Lee", "picture": "https://example.com/p.png", "iss": "https://accounts.google.com"}


def test_first_and_repeat_login(db):
    user, created = login_from_claims(db, GOOGLE)
    assert created and user.email == "sam@example.com" and user.name == "Sam Lee"
    again, created2 = login_from_claims(db, {**GOOGLE, "name": "Samuel Lee"})
    assert not created2 and again.id == user.id and again.name == "Samuel Lee"


def test_accepts_objects_with_to_dict_like_st_user(db):
    class FakeStUser:
        def to_dict(self):
            return dict(GOOGLE)
    user, created = login_from_claims(db, FakeStUser())
    assert created and user.auth_sub == "1234567890"


@pytest.mark.parametrize("bad", [{**GOOGLE, "is_logged_in": False}, {**GOOGLE, "email_verified": False},
                                 {**GOOGLE, "sub": None}, {**GOOGLE, "email": ""}, {}])
def test_rejects_unverified_or_incomplete_claims(db, bad):
    with pytest.raises(ValidationError):
        login_from_claims(db, bad)


def test_rejects_garbage_input(db):
    with pytest.raises(ValidationError):
        login_from_claims(db, "not-claims")
