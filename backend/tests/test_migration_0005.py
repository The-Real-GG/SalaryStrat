"""Migration 0005 (budget) on a real SQLite file: existing spending becomes line items, scores can't change."""
import sqlite3

from backend.tests.test_migration_0004 import alembic


def test_existing_spending_becomes_line_items_and_the_migration_reverses(tmp_path):
    path = tmp_path / "m.db"
    alembic(path, "upgrade", "0004")
    con = sqlite3.connect(path)
    con.executescript("""
      INSERT INTO users(auth_provider, auth_sub, email, is_active, created_at) VALUES ('google','s','a@b.c',1,'2026-01-01');
      INSERT INTO portfolios(user_id,name,is_active,employment_status,job_stability,risk_tolerance,dependents,
                             target_retirement_age,created_at,updated_at)
        VALUES (1,'Filled',1,'employed','high','moderate',0,67,'2026-01-01','2026-01-01'),
               (1,'Empty',1,'employed','high','moderate',0,67,'2026-01-01','2026-01-01');
      INSERT INTO expenses(portfolio_id,housing,transportation,food,utilities,insurance,healthcare,education,
                           entertainment,subscriptions,other,essential_monthly)
        VALUES (1,650,450,650,220,300,100,0,200,50,40,NULL), (2,0,0,0,0,0,0,0,0,0,0,1234);
    """)
    con.commit(); con.close()

    alembic(path, "upgrade", "head")
    con = sqlite3.connect(path)
    items = con.execute("SELECT category, bucket, kind, amount, frequency FROM expense_items WHERE portfolio_id=1 "
                        "ORDER BY id").fetchall()
    assert [i[0] for i in items] == ["housing", "transportation", "food", "utilities", "insurance", "healthcare",
                                     "entertainment", "subscriptions", "other"]          # zero-valued education skipped
    assert all(i[4] == "monthly" for i in items)
    needs = sum(i[3] for i in items if i[1] == "need")
    assert needs == 650 + 450 + 650 + 220 + 300 + 100                                      # exactly the old "essential" fields
    assert con.execute("SELECT COUNT(*) FROM expense_items WHERE portfolio_id=2").fetchone() == (0,)
    assert con.execute("SELECT target_needs_pct, target_wants_pct, target_savings_pct, essential_monthly, housing "
                       "FROM expenses WHERE portfolio_id IN (1,2) ORDER BY portfolio_id").fetchall() == [
        (0.5, 0.3, 0.2, None, 650), (0.5, 0.3, 0.2, 1234, 0)]                              # totals and override untouched
    con.close()
    assert "No new upgrade operations detected" in alembic(path, "check")

    alembic(path, "downgrade", "0004")
    con = sqlite3.connect(path)
    assert "expense_items" not in {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "target_needs_pct" not in [r[1] for r in con.execute("PRAGMA table_info(expenses)")]
    assert con.execute("SELECT housing FROM expenses WHERE portfolio_id=1").fetchone() == (650,)
    con.close()
    alembic(path, "upgrade", "head")
