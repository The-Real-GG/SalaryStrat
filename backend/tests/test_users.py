import pytest

from backend.app.repositories import user_repository as users
from backend.app.repositories.errors import ConflictError, NotFoundError, ValidationError


def test_first_login_creates_user(db):
    user, created = users.get_or_create_from_oidc(db, sub="g-1", email="A@Example.com", name="Ann",
                                                  avatar_url="http://x/y.png")
    assert created and user.id is not None
    assert user.email == "a@example.com"          # normalised to lower case
    assert user.auth_provider == "google"


def test_second_login_updates_instead_of_duplicating(db):
    first, _ = users.get_or_create_from_oidc(db, sub="g-1", email="a@example.com", name="Ann")
    again, created = users.get_or_create_from_oidc(db, sub="g-1", email="new@example.com", name="Ann B.")
    assert not created and again.id == first.id
    assert again.email == "new@example.com" and again.name == "Ann B."
    assert again.last_login_at is not None


def test_same_email_different_sub_is_rejected(db):
    users.get_or_create_from_oidc(db, sub="g-1", email="a@example.com")
    with pytest.raises(ConflictError):
        users.get_or_create_from_oidc(db, sub="g-2", email="a@example.com")


@pytest.mark.parametrize("kwargs", [dict(sub="", email="a@b.c"), dict(sub="x", email=""),
                                    dict(sub="x", email="a@b.c", provider="github")])
def test_bad_login_claims(db, kwargs):
    with pytest.raises(ValidationError):
        users.get_or_create_from_oidc(db, **kwargs)


def test_update_profile(db, alice):
    users.update_profile(db, alice.id, age=30, city="Houston", state="TX")
    assert users.get_user(db, alice.id).age == 30


@pytest.mark.parametrize("fields", [dict(age=0), dict(age=150), dict(age=-3), dict(age="old"),
                                    dict(email="evil@x.com"), dict(auth_sub="hijack"), dict(is_active=False),
                                    dict(id=99)])
def test_update_profile_rejects_bad_or_protected(db, alice, fields):
    with pytest.raises(ValidationError):
        users.update_profile(db, alice.id, **fields)


def test_get_missing_user(db):
    with pytest.raises(NotFoundError):
        users.get_user(db, 12345)


def test_delete_user_cascades_everything(db, alice):
    from backend.app.models import Debt, Portfolio
    from backend.app.repositories import portfolio_repository as pr
    p = pr.create_portfolio(db, alice.id)
    pr.add_item(db, alice.id, p.id, "debt", name="Visa", debt_type="credit_card", balance=10, apr=0.2,
                minimum_payment=1)
    users.delete_user(db, alice.id)
    db.expire_all()
    assert db.query(Portfolio).count() == 0 and db.query(Debt).count() == 0
