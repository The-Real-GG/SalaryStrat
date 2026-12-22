"""Migration 0008 (Kelly assumptions) on a real SQLite file: existing data untouched, table works, reversible."""
import sqlite3

from backend.tests.test_migration_0004 import alembic


def test_new_table_arrives_empty_enforces_limits_and_reverses(tmp_path):
    path = tmp_path / "m.db"
    alembic(path, "upgrade", "0007")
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
    assert con.execute("SELECT COUNT(*) FROM kelly_assumptions").fetchone() == (0,)
    assert con.execute("SELECT name, risk_tolerance FROM portfolios").fetchone() == ("Filled", "moderate")
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("INSERT INTO kelly_assumptions(portfolio_id) VALUES (1)")
    assert con.execute("SELECT equity_return, equity_volatility, risk_free_rate FROM kelly_assumptions").fetchone() == (None, None, None)
    for bad in ("UPDATE kelly_assumptions SET equity_return = 0.6", "UPDATE kelly_assumptions SET equity_return = -0.1",
                "UPDATE kelly_assumptions SET equity_volatility = 0", "UPDATE kelly_assumptions SET equity_volatility = 1.5",
                "UPDATE kelly_assumptions SET risk_free_rate = 0.3"):
        try:
            con.execute(bad)
        except sqlite3.IntegrityError:
            continue
        raise AssertionError(f"database accepted: {bad}")
    con.execute("DELETE FROM portfolios WHERE id=1")
    assert con.execute("SELECT COUNT(*) FROM kelly_assumptions").fetchone() == (0,)      # plan delete removes its row
    con.commit(); con.close()
    assert "No new upgrade operations detected" in alembic(path, "check")

    alembic(path, "downgrade", "0007")
    con = sqlite3.connect(path)
    assert "kelly_assumptions" not in {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    con.close()
    alembic(path, "upgrade", "head")
