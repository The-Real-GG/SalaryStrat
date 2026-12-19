"""Migration 0004 (income earners) on a real SQLite file: existing income is carried over, models and migrations agree."""
import os
import pathlib
import sqlite3
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]


def alembic(db_path, *args):
    env = {**os.environ, "ALLOW_SQLITE": "1", "DATABASE_URL": f"sqlite:///{db_path}", "APP_ENV": "development"}
    result = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout + result.stderr


def test_existing_income_becomes_the_first_earner_and_the_migration_reverses(tmp_path):
    path = tmp_path / "m.db"
    alembic(path, "upgrade", "0003")
    con = sqlite3.connect(path)
    con.executescript("""
      INSERT INTO users(auth_provider, auth_sub, email, is_active, created_at) VALUES ('google','s','a@b.c',1,'2026-01-01');
      INSERT INTO portfolios(user_id,name,is_active,employment_status,job_stability,risk_tolerance,dependents,
                             target_retirement_age,created_at,updated_at)
        VALUES (1,'With income',1,'employed','high','moderate',0,67,'2026-01-01','2026-01-01'),
               (1,'No income',1,'employed','high','moderate',0,67,'2026-01-01','2026-01-01'),
               (1,'Gross only',1,'employed','high','moderate',0,67,'2026-01-01','2026-01-01');
      INSERT INTO income VALUES (1, 7500, 5600, 200, 5000), (2, 0, 0, 0, 0), (3, 4000, 0, 0, 0);
    """)
    con.commit(); con.close()

    alembic(path, "upgrade", "head")
    con = sqlite3.connect(path)
    earners = con.execute("SELECT portfolio_id, position, pay_amount, pay_basis, hours_per_week, weeks_per_year, "
                          "annual_bonus, take_home_monthly FROM income_earners ORDER BY portfolio_id").fetchall()
    assert earners == [(1, 1, 7500, "month", 40, 52, 5000, 5600), (3, 1, 4000, "month", 40, 52, 0, None)]
    assert [r[0] for r in con.execute("SELECT household_type FROM income")] == ["single"] * 3
    assert con.execute("SELECT gross_monthly_income, net_monthly_income FROM income WHERE portfolio_id=1").fetchone() == (7500, 5600)
    con.close()
    assert "No new upgrade operations detected" in alembic(path, "check")          # models == migrations

    alembic(path, "downgrade", "0003")
    con = sqlite3.connect(path)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "income_earners" not in tables
    assert "household_type" not in [r[1] for r in con.execute("PRAGMA table_info(income)")]
    assert con.execute("SELECT gross_monthly_income FROM income WHERE portfolio_id=1").fetchone() == (7500,)
    con.close()
