"""Migration 0006 (tax profile + saved links) on a real SQLite file: existing data untouched, tables work, reversible."""
import sqlite3

from backend.tests.test_migration_0004 import alembic


def test_new_tables_arrive_empty_and_nothing_existing_changes_and_it_reverses(tmp_path):
    path = tmp_path / "m.db"
    alembic(path, "upgrade", "0005")
    con = sqlite3.connect(path)
    con.executescript("""
      INSERT INTO users(auth_provider, auth_sub, email, is_active, created_at) VALUES ('google','s','a@b.c',1,'2026-01-01');
      INSERT INTO portfolios(user_id,name,is_active,employment_status,job_stability,risk_tolerance,dependents,
                             target_retirement_age,created_at,updated_at)
        VALUES (1,'Filled',1,'employed','high','moderate',0,67,'2026-01-01','2026-01-01');
      INSERT INTO income(portfolio_id,gross_monthly_income,net_monthly_income,other_monthly_income,annual_bonus,household_type)
        VALUES (1,8000,6000,0,0,'single');
      INSERT INTO expense_items(portfolio_id,name,category,bucket,kind,amount,frequency)
        VALUES (1,'Rent','housing','need','fixed',1500,'monthly');
    """)
    con.commit(); con.close()

    alembic(path, "upgrade", "head")
    con = sqlite3.connect(path)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"tax_profiles", "resource_links"} <= tables
    assert con.execute("SELECT COUNT(*) FROM tax_profiles").fetchone() == (0,)
    assert con.execute("SELECT COUNT(*) FROM resource_links").fetchone() == (0,)
    assert con.execute("SELECT gross_monthly_income, net_monthly_income FROM income").fetchone() == (8000, 6000)
    assert con.execute("SELECT name, amount FROM expense_items").fetchone() == ("Rent", 1500)

    con.execute("PRAGMA foreign_keys=ON")                                      # the new tables accept data and cascade
    con.execute("INSERT INTO tax_profiles(portfolio_id) VALUES (1)")
    assert con.execute("SELECT state_tax_rate, hsa_coverage, age_1, has_plan_1 FROM tax_profiles").fetchone() == (0, "none", None, None)
    con.execute("INSERT INTO resource_links(user_id,name,url,category,created_at) VALUES (1,'x','https://x.com','other','2026-01-01')")
    con.commit()
    for bad in ("INSERT INTO tax_profiles(portfolio_id, hsa_coverage) VALUES (2,'gold')",
                "UPDATE tax_profiles SET state_tax_rate = 0.5", "UPDATE tax_profiles SET age_1 = 3",
                "UPDATE tax_profiles SET match_cap_1 = 2"):
        try:
            con.execute(bad)
        except sqlite3.IntegrityError:
            continue
        raise AssertionError(f"database accepted: {bad}")
    con.execute("DELETE FROM portfolios WHERE id=1")
    assert con.execute("SELECT COUNT(*) FROM tax_profiles").fetchone() == (0,)          # plan delete removes its profile
    con.execute("DELETE FROM users WHERE id=1")
    assert con.execute("SELECT COUNT(*) FROM resource_links").fetchone() == (0,)         # user delete removes their links
    con.commit(); con.close()
    assert "No new upgrade operations detected" in alembic(path, "check")

    alembic(path, "downgrade", "0005")
    con = sqlite3.connect(path)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not ({"tax_profiles", "resource_links"} & tables) and "expense_items" in tables
    con.close()
    alembic(path, "upgrade", "head")
