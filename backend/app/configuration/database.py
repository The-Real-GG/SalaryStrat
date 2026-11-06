"""
Database engine and session helpers.

Streamlit re-runs the whole script on every click, but imported modules (like this one)
are loaded only once per server process, so the module-level `engine` below is created
once and shared by every user session. No @st.cache_resource is needed.

Two ways to get a session:
  * Streamlit / services / scripts:  `with session_scope() as db: ...`
  * FastAPI (optional API layer):    `Depends(get_db)` in dependencies.py (unchanged)
"""
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.app.configuration.config import DATABASE_URL, IS_SQLITE

if IS_SQLITE:
    # Streamlit serves each session on its own thread; SQLite must allow that.
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,   # transparently replaces connections a serverless DB (e.g. Neon) has dropped
        pool_recycle=300,     # recycle connections every 5 minutes
        pool_size=5,
        max_overflow=5,
    )

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,   # lets us return ORM objects to the UI after the session closes
    bind=engine,
)

Base = declarative_base()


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
