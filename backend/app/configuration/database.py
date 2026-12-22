"""
Database engine and session helpers.

Streamlit re-runs the whole script on every click, but imported modules (like this one)
are loaded only once per server process, so the module-level `engine` below is created
once and shared by every user session. No @st.cache_resource is needed.

Usage anywhere in the app (Streamlit pages, services, scripts, tests):

    with session_scope() as db:
        ...
"""
from contextlib import contextmanager

from sqlalchemy import MetaData, create_engine, event, text
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.app.configuration.config import DATABASE_URL, DB_MAX_OVERFLOW, DB_POOL_SIZE, IS_SQLITE

if IS_SQLITE:
    # Streamlit serves each session on its own thread; SQLite must allow that.
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _record):
        # SQLite ignores foreign keys (and ON DELETE CASCADE) unless told otherwise.
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
else:
    _connect_args = {}
    # Supabase "transaction pooler" (port 6543) does not support prepared statements,
    # which psycopg 3 uses by default. Turn them off for that connection mode.
    if ":6543" in DATABASE_URL:
        _connect_args["prepare_threshold"] = None
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,   # transparently replaces connections the server has dropped
        pool_recycle=300,     # recycle connections every 5 minutes
        pool_size=DB_POOL_SIZE,
        max_overflow=DB_MAX_OVERFLOW,
        connect_args=_connect_args,
    )

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,   # lets us return ORM objects to the UI after the session closes
    bind=engine,
)

# Explicit constraint names keep Alembic migrations deterministic on every database.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
Base = declarative_base(metadata=MetaData(naming_convention=NAMING_CONVENTION))


@contextmanager
def session_scope():
    """Open a session, commit if the block succeeds, roll back if it raises, always close."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_connection() -> tuple[bool, str]:
    """Cheap connectivity test used by smoke tests and a future health page."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "Database connection OK"
    except Exception as exc:
        return False, f"Database connection failed: {exc}"