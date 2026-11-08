import json

import pytest

from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories import user_repository as users
from backend.app.repositories.errors import NotFoundError
from backend.app.scripts.seed import seed_demo
from backend.app.services import analysis_service as svc
from backend.app.services.errors import IncompleteProfileError


@pytest.fixture()
def demo(db):
    return seed_demo(db)


def test_run_analysis_end_to_end(db, demo):
    uid, pid = demo
    r = svc.run_analysis(db, uid, pid)
    assert 0 <= r.composite_score <= 100 and r.grade in {"Excellent", "Good", "Fair", "At Risk"}
    assert set(r.sub_scores) == {"emergency", "debt", "savings", "retirement", "insurance", "investment"}
    assert r.snapshot_id and r.created_at and r.reused is False
    assert {"savings", "emergency_fund", "debt", "retirement", "insurance", "investment"} <= set(r.domains)
    assert r.assumptions and r.recommendations
    assert r.unscored == {} and set(r.points_lost) == set(r.sub_scores)
    ps = r.plan_summary
    assert ps["total_allocated"] <= ps["monthly_surplus"] == 960          # waterfall never overspends


def test_sub_scores_match_independent_arithmetic(db, demo):
    """Recompute three sub-scores by hand from the seed data, without using the engine."""
    uid, pid = demo
    s = svc.run_analysis(db, uid, pid).sub_scores
    base_expense = 2420 + 1910                       # essential expenses + all debt minimums
    # tolerance 0.2: the engine rounds 'months covered' to 2 decimals before scoring
    assert s["emergency"] == pytest.approx(12500 / base_expense / 6 * 100, abs=0.2)
    surplus = 5800 - (2930 + 1910)                   # net income minus expenses and debt payments
    rate = (surplus + 600) / (5800 + 600)            # plus 450 + 150 pre-tax savings
    assert s["savings"] == min(100.0, round(rate / 0.20 * 100, 1))
    gross_monthly = 95000 / 12
    dti = 1910 / gross_monthly                       # debt-to-income is measured on GROSS income
    base = 100 - (dti - 0.10) / 0.40 * 100           # 100 at <=10% DTI, 0 at 50%
    penalty = max(5.0, min(30.0, (4200 / 95000) / 0.10 * 30))   # 23.99% card = 4.4% of annual income
    assert s["debt"] == pytest.approx(base - penalty, abs=0.1)


def test_debt_analysis_now_runs(db, demo):
    """Regression: the engine used to skip debt analysis entirely (it imported a function that doesn't exist)."""
    uid, pid = demo
    debt = svc.run_analysis(db, uid, pid).domains["debt"]
    assert debt["has_high_interest_debt"] is True and debt["total_minimum_payments"] == 1910
    assert any(a["category"] == "DEBT" for a in svc.run_analysis(db, uid, pid).recommendations)


def test_result_is_json_safe_and_saved(db, demo):
    uid, pid = demo
    r = svc.run_analysis(db, uid, pid)
    json.dumps(r.to_dict(), default=str, allow_nan=False)        # no infinity / NaN anywhere
    saved = svc.get_latest_analysis(db, uid, pid)
    assert saved.snapshot_id == r.snapshot_id and saved.composite_score == r.composite_score
    assert saved.sub_scores == r.sub_scores and saved.recommendations == r.recommendations


def test_unchanged_inputs_reuse_snapshot_and_changes_create_new_one(db, demo):
    uid, pid = demo
    first = svc.run_analysis(db, uid, pid)
    again = svc.run_analysis(db, uid, pid)
    assert again.reused and again.snapshot_id == first.snapshot_id
    forced = svc.run_analysis(db, uid, pid, force=True)
    assert not forced.reused and forced.snapshot_id != first.snapshot_id
    pr.upsert_income(db, uid, pid, gross_monthly_income=9000, net_monthly_income=7000)
    changed = svc.run_analysis(db, uid, pid)
    assert not changed.reused and changed.snapshot_id != forced.snapshot_id
    assert changed.sub_scores != first.sub_scores


def test_engine_version_bump_forces_recompute(db, demo, monkeypatch):
    uid, pid = demo
    first = svc.run_analysis(db, uid, pid)
    monkeypatch.setattr(svc, "ENGINE_VERSION", "999")
    assert not svc.run_analysis(db, uid, pid).reused and first.snapshot_id


def test_score_history_is_oldest_first(db, demo):
    uid, pid = demo
    svc.run_analysis(db, uid, pid)
    pr.upsert_income(db, uid, pid, gross_monthly_income=9000, net_monthly_income=6500)
    svc.run_analysis(db, uid, pid)
    history = svc.get_score_history(db, uid, pid)
    assert len(history) == 2 and history[0]["created_at"] <= history[1]["created_at"]
    assert history[1]["composite_score"] > history[0]["composite_score"]      # more income -> better score


def test_incomplete_profile_is_reported_not_guessed(db, alice):
    p = pr.create_portfolio(db, alice.id)
    with pytest.raises(IncompleteProfileError) as err:
        svc.run_analysis(db, alice.id, p.id)
    assert {x["field"] for x in err.value.problems} >= {"age", "gross_monthly_income"}
    assert svc.get_latest_analysis(db, alice.id, p.id) is None


def test_other_users_cannot_run_or_read(db, demo, bob):
    uid, pid = demo
    svc.run_analysis(db, uid, pid)
    for call in (lambda: svc.run_analysis(db, bob.id, pid), lambda: svc.get_latest_analysis(db, bob.id, pid),
                 lambda: svc.get_score_history(db, bob.id, pid), lambda: svc.get_overview(db, bob.id, pid)):
        with pytest.raises(NotFoundError):
            call()


def test_overview(db, demo):
    uid, pid = demo
    o = svc.get_overview(db, uid, pid)
    assert o["net_worth"] == 12500 + 50800 + 310000 - 230700 and o["monthly_surplus"] == 960


def test_never_pays_off_debt_does_not_break_saving(db, alice):
    """A debt whose payment doesn't cover interest makes the engine return infinity; it must still save."""
    users.update_profile(db, alice.id, age=40)
    p = pr.create_portfolio(db, alice.id)
    pr.upsert_income(db, alice.id, p.id, gross_monthly_income=5000, net_monthly_income=4000)
    pr.upsert_expenses(db, alice.id, p.id, food=500)
    pr.add_item(db, alice.id, p.id, "debt", name="Underwater", debt_type="credit_card", balance=20000,
                apr=0.25, minimum_payment=50)
    r = svc.run_analysis(db, alice.id, p.id)
    assert r.domains["debt"]["longest_payoff_months"] is not None
    assert [s for s in r.domains["debt"]["debt_summaries"] if s["months_to_payoff"] is None]
    assert svc.get_latest_analysis(db, alice.id, p.id).snapshot_id == r.snapshot_id


def test_engine_importable_and_handles_debts_directly():
    from backend.app.financial_engine.financial_health import calculate_financial_health
    report = calculate_financial_health({"age": 30, "net_monthly_income": 4000, "monthly_expenses": 3000,
                                         "annual_gross_income": 60000, "current_liquid_savings": 3000,
                                         "debts": [{"name": "Card", "balance": 5000, "apr": 0.22,
                                                    "minimum_payment": 150}]})
    assert report["domain_analyses"]["debt"]["has_high_interest_debt"] is True
