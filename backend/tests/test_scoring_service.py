"""Scoring service: preference, benchmark snapshots kept apart from SalaryStrat history, well-being, comparison."""
import pytest

from backend.app.repositories import analysis_repository as snaps
from backend.app.repositories import user_repository as users
from backend.app.repositories.errors import RepositoryError
from backend.app.scripts.seed import seed_demo
from backend.app.services import analysis_service, scoring_service as S


def _user(db, n=1, age=40):
    u = users.get_or_create_from_oidc(db, sub=f"s{n}", email=f"u{n}@x.com", name=f"U{n}")
    u = u[0] if isinstance(u, tuple) else u
    u.age = age
    db.commit()
    return u


def test_preference_defaults_persists_and_is_validated(db):
    uid, _ = seed_demo(db)
    assert S.get_preferred(db, uid) == "salarystrat"
    assert S.set_preferred(db, uid, "cfpb") == "cfpb" and S.get_preferred(db, uid) == "cfpb"
    with pytest.raises(Exception):
        S.set_preferred(db, uid, "astrology")
    assert S.get_preferred(db, uid) == "cfpb"


def test_benchmark_on_demo_data_scores_and_is_saved_once(db):
    uid, pid = seed_demo(db)
    first = S.run_benchmark(db, uid, pid)
    assert first["score"] is not None and first["saved"] and len(first["ratios"]) == 5
    S.run_benchmark(db, uid, pid)
    assert len(S.benchmark_history(db, uid, pid)) == 1                       # unchanged inputs: no new snapshot


def test_benchmark_history_is_separate_from_salarystrat_history(db):
    uid, pid = seed_demo(db)
    S.run_benchmark(db, uid, pid)
    analysis_service.run_analysis(db, uid, pid)
    sal = snaps.list_snapshots(db, uid, pid, limit=50)
    assert sal and all(s.method == "salarystrat" for s in sal)
    ben = snaps.list_snapshots(db, uid, pid, limit=50, method="benchmark")
    assert len(ben) == 1 and ben[0].method == "benchmark"
    assert snaps.latest_snapshot(db, uid, pid).method == "salarystrat"
    assert snaps.latest_snapshot(db, uid, pid, method="benchmark").method == "benchmark"


def test_snapshot_rejects_an_unknown_method(db):
    uid, pid = seed_demo(db)
    with pytest.raises(Exception):
        snaps.add_snapshot(db, uid, pid, composite_score=50, grade="Fair", input_json={}, result_json={}, method="cfpb")


def test_wellbeing_saves_scores_and_lists_oldest_first(db):
    u = _user(db, age=40)
    a = S.save_wellbeing(db, u.id, [2] * 10)
    b = S.save_wellbeing(db, u.id, [0, 0, 4, 0, 4, 4, 4, 0, 4, 4])
    assert (a["score"], a["total"], a["age_group"]) == (50, 20, "18-61") and b["score"] == 86
    assert [h["composite_score"] for h in S.wellbeing_history(db, u.id)] == [50.0, 86.0]


def test_wellbeing_needs_age_and_complete_answers(db):
    u = _user(db, age=40)
    with pytest.raises(RepositoryError):
        S.save_wellbeing(db, u.id, [1] * 9)
    u.age = None
    db.commit()
    with pytest.raises(RepositoryError) as e:
        S.save_wellbeing(db, u.id, [1] * 10)
    assert "age" in str(e.value).lower()
    assert S.wellbeing_history(db, u.id) == []


def test_wellbeing_is_private_to_each_user(db):
    a, b = _user(db, 1), _user(db, 2)
    S.save_wellbeing(db, a.id, [2] * 10)
    assert len(S.wellbeing_history(db, a.id)) == 1 and S.wellbeing_history(db, b.id) == []


def test_comparison_verdicts():
    bench = {"ratios": [{"key": "emergency", "score": 90.0}, {"key": "housing", "score": 100.0}, {"key": "debt", "score": 20.0},
                        {"key": "retire_rate", "score": None}, {"key": "retire_multiple", "score": None}]}
    rows = {r.theme: r for r in S.compare({"emergency": 95, "debt": 90, "retirement": 80}, bench)}
    assert rows["Emergency savings"].verdict == "agree"
    assert rows["Debt load"].verdict == "differ" and rows["Debt load"].benchmark == 60.0
    assert rows["Retirement"].verdict == "one-sided" and rows["Retirement"].benchmark is None
    assert all(r.note for r in rows.values())
    assert {r.verdict for r in S.compare(None, None)} == {"one-sided"}
