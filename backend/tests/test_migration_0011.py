"""Migration 0011 (lesson progress): existing data untouched, table enforces limits, cascades, reversible."""
import sqlite3

from backend.tests.test_migration_0004 import alembic


def test_new_table_arrives_empty_enforces_limits_and_reverses(tmp_path):
    path = tmp_path / "m.db"
    alembic(path, "upgrade", "0010")
    con = sqlite3.connect(path)
    con.execute("INSERT INTO users(auth_provider, auth_sub, email, is_active, created_at) VALUES ('google','s','a@b.c',1,'2026-01-01')")
    con.commit(); con.close()
    alembic(path, "upgrade", "head")
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys=ON")
    assert con.execute("SELECT COUNT(*) FROM lesson_progress").fetchone() == (0,)
    assert con.execute("SELECT COUNT(*) FROM users").fetchone() == (1,)
    con.execute("INSERT INTO lesson_progress(user_id,lesson_id,best_score,xp,completed_at) VALUES (1,'a',80,15,'2026-01-01')")
    assert con.execute("SELECT attempts FROM lesson_progress").fetchone() == (1,)
    for bad in ("best_score = 101", "best_score = -1", "attempts = 0", "xp = -1"):
        try:
            con.execute(f"UPDATE lesson_progress SET {bad}")
        except sqlite3.IntegrityError:
            continue
        raise AssertionError(f"database accepted: {bad}")
    con.execute("DELETE FROM users WHERE id=1")
    assert con.execute("SELECT COUNT(*) FROM lesson_progress").fetchone() == (0,)
    con.commit(); con.close()
    alembic(path, "downgrade", "0010")
    con = sqlite3.connect(path)
    assert con.execute("SELECT name FROM sqlite_master WHERE name='lesson_progress'").fetchone() is None
