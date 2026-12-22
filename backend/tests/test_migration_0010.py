"""Migration 0010 (forecast assumptions) on a real SQLite file: existing data untouched, table works, reversible."""
import sqlite3

from backend.tests.test_migration_0004 import alembic


def test_new_table_arrives_empty_enforces_limits_and_reverses(tmp_path):
    path = tmp_path / "m.db"
    alembic(path, "upgrade", "0009")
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
    assert con.execute("SELECT COUNT(*) FROM forecast_assumptions").fetchone() == (0,)
    assert con.execute("SELECT name, risk_tolerance FROM portfolios").fetchone() == ("Filled", "moderate")
    assert con.execute("SELECT COUNT(*) FROM users").fetchone() == (1,)
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("INSERT INTO forecast_assumptions(portfolio_id) VALUES (1)")
    row = con.execute("SELECT * FROM forecast_assumptions").fetchone()
    assert row[0] == 1 and all(v is None for v in row[1:])
    con.execute("UPDATE forecast_assumptions SET stock_return = 0.07, retirement_age = 60, method = 'history', "
                "redirect_debt_payments = 0, stock_bond_correlation = -0.3")
    for bad in ("stock_return = 0.4", "stock_return = -0.1", "stock_volatility = 0.9", "bond_return = 0.3", "bond_volatility = 0.6",
                "stock_bond_correlation = 1.5", "inflation = 0.2", "cash_rate = 0.3", "equity_share = 1.1", "equity_share = -0.1",
                "monthly_contribution = -1", "other_retirement_income = -1", "retirement_age = 120", "end_age = 0", "method = 'magic'"):
        try:
            con.execute(f"UPDATE forecast_assumptions SET {bad}")
        except sqlite3.IntegrityError:
            continue
        raise AssertionError(f"database accepted: {bad}")
    con.execute("DELETE FROM portfolios WHERE id=1")
    assert con.execute("SELECT COUNT(*) FROM forecast_assumptions").fetchone() == (0,)      # plan delete removes its row
    con.commit(); con.close()
    assert "No new upgrade operations detected" in alembic(path, "check")

    alembic(path, "downgrade", "0009")
    con = sqlite3.connect(path)
    assert "forecast_assumptions" not in {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    con.close()
    alembic(path, "upgrade", "head")
