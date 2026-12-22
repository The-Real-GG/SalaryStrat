"""
Test database: fresh in-memory SQLite per test (fast, no setup).
To run the same tests against real Postgres:  TEST_DATABASE_URL=postgresql://... pytest
(the schema is created and dropped by the tests, so use an empty scratch database).
"""
import os

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import backend.app.models  # noqa: F401  registers tables
from backend.app.configuration.config import _normalize_database_url
from backend.app.configuration.database import Base
from backend.app.repositories import user_repository as users

TEST_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture(autouse=True)
def _ignore_real_assistant_secrets(monkeypatch):
    """Tests must not pick up a real GROQ_API_KEY / AGENT_* from your own .streamlit/secrets.toml (they set them in the
    environment when they need them)."""
    from backend.app.configuration import config
    real = config._secret
    monkeypatch.setattr(config, "_secret", lambda key: None if key.startswith(("AGENT_", "GROQ_")) else real(key))


@pytest.fixture()
def db():
    if TEST_URL:
        engine = create_engine(_normalize_database_url(TEST_URL))
    else:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

        @event.listens_for(engine, "connect")
        def _fk(dbapi_connection, _):
            cur = dbapi_connection.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)()
    yield session
    session.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


def make_user(db, n=1):
    user, _ = users.get_or_create_from_oidc(db, sub=f"sub-{n}", email=f"user{n}@example.com", name=f"User {n}")
    db.flush()
    return user


@pytest.fixture()
def alice(db):
    return make_user(db, 1)


@pytest.fixture()
def bob(db):
    return make_user(db, 2)