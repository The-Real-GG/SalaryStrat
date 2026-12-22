"""Migration 0007 (score methods) on a real SQLite file: existing snapshots become 'salarystrat', users get a default."""
import sqlite3

from backend.tests.test_migration_0004 import alembic


def test_existing_rows_get_defaults_new_table_works_and_it_reverses(tmp_path):
    path = tmp_path / "m.db"
    alembic(path, "upgrade", "0006")
    con = sqlite3.connect(path)
    con.executescript("""
      INSERT INTO users(auth_provider, auth_sub, email, is_active, created_at) VALUES ('google','s','a@b.c',1,'2026-01-01');
      INSERT INTO portfolios(user_id,name,is_active,employment_status,job_stability,risk_tolerance,dependents,
                             target_retirement_age,created_at,updated_at)
        VALUES (1,'Filled',1,'employed','high','moderate',0,67,'2026-01-01','2026-01-01');
    """)
    cols = [r[1] for r in con.execute("PRAGMA table_info(analysis_snapshots)")]
    vals = {"portfolio_id": 1, "user_id": 1, "created_at": "'2026-01-02'", "composite_score": 61.5, "grade": "'Good'",
            "input_json": "'{}'", "result_json": "'{}'", "engine_version": "'1'"}
    use = {k: v for k, v in vals.items() if k in cols}
    con.execute(f"INSERT INTO analysis_snapshots({','.join(use)}) VALUES ({','.join(str(v) for v in use.values())})")
    con.commit(); con.close()

    alembic(path, "upgrade", "head")
    con = sqlite3.connect(path)
    assert con.execute("SELECT method, composite_score FROM analysis_snapshots").fetchone() == ("salarystrat", 61.5)
    assert con.execute("SELECT preferred_score FROM users").fetchone() == ("salarystrat",)
    assert con.execute("SELECT COUNT(*) FROM portfolios").fetchone() == (1,)          # parents survive the migration
    assert con.execute("SELECT COUNT(*) FROM wellbeing_responses").fetchone() == (0,)

    con.execute("PRAGMA foreign_keys=ON")
    con.execute("INSERT INTO wellbeing_responses(user_id,created_at,answers,age_group,total,score) "
                "VALUES (1,'2026-01-03','[1,1,1,1,1,1,1,1,1,1]','18-61',30,63)")
    for bad in ("UPDATE analysis_snapshots SET method='cfpb'",
                "INSERT INTO wellbeing_responses(user_id,created_at,answers,age_group,total,score) VALUES (1,'2026-01-03','[]','18-61',41,63)",
                "INSERT INTO wellbeing_responses(user_id,created_at,answers,age_group,total,score) VALUES (1,'2026-01-03','[]','18-61',30,101)"):
        try:
            con.execute(bad)
        except sqlite3.IntegrityError:
            continue
        raise AssertionError(f"database accepted: {bad}")
    con.execute("DELETE FROM users WHERE id=1")
    assert con.execute("SELECT COUNT(*) FROM wellbeing_responses").fetchone() == (0,)   # deleting a user removes their answers
    con.commit(); con.close()
    assert "No new upgrade operations detected" in alembic(path, "check")

    alembic(path, "downgrade", "0006")
    con = sqlite3.connect(path)
    assert "wellbeing_responses" not in {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "method" not in [r[1] for r in con.execute("PRAGMA table_info(analysis_snapshots)")]
    assert "preferred_score" not in [r[1] for r in con.execute("PRAGMA table_info(users)")]
    con.close()
    alembic(path, "upgrade", "head")
