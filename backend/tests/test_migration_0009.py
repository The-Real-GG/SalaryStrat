"""Migration 0009 (AI assistant) on a real SQLite file: existing users keep their data, counters work, reversible."""
import sqlite3

from backend.tests.test_migration_0004 import alembic


def test_consent_column_and_usage_table_arrive_and_reverse(tmp_path):
    path = tmp_path / "m.db"
    alembic(path, "upgrade", "0008")
    con = sqlite3.connect(path)
    con.executescript("""
      INSERT INTO users(auth_provider, auth_sub, email, is_active, created_at) VALUES ('google','s','a@b.c',1,'2026-01-01');
      INSERT INTO portfolios(user_id,name,is_active,employment_status,job_stability,risk_tolerance,dependents,
                             target_retirement_age,created_at,updated_at)
        VALUES (1,'Filled',1,'employed','high','moderate',0,67,'2026-01-01','2026-01-01');
    """)
    con.commit(); con.close()

    alembic(path, "upgrade", "head")
    con = sqlite3.connect(path)
    assert con.execute("SELECT agent_consent_at FROM users").fetchone() == (None,)          # nobody is opted in by the migration
    assert con.execute("SELECT COUNT(*) FROM portfolios").fetchone() == (1,)
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("INSERT INTO agent_usage(user_id, day) VALUES (1,'2026-12-21')")
    assert con.execute("SELECT questions, tokens FROM agent_usage").fetchone() == (0, 0)
    for bad in ("INSERT INTO agent_usage(user_id, day) VALUES (1,'2026-12-21')",         # one row per person per day
                "UPDATE agent_usage SET questions = -1",
                "INSERT INTO agent_usage(user_id, day) VALUES (99,'2026-12-22')"):       # no such user
        try:
            con.execute(bad)
        except sqlite3.IntegrityError:
            continue
        raise AssertionError(f"database accepted: {bad}")
    con.execute("DELETE FROM users WHERE id=1")
    assert con.execute("SELECT COUNT(*) FROM agent_usage").fetchone() == (0,)              # deleting a person removes their counts
    con.commit(); con.close()
    assert "No new upgrade operations detected" in alembic(path, "check")

    alembic(path, "downgrade", "0008")
    con = sqlite3.connect(path)
    assert "agent_usage" not in {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "agent_consent_at" not in [r[1] for r in con.execute("PRAGMA table_info(users)")]
    con.close()
    alembic(path, "upgrade", "head")
