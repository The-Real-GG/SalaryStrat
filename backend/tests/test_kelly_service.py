"""Kelly service: defaults, the person's own assumptions, isolation, and no effect on the existing analysis."""
import pytest

from backend.app.repositories.errors import NotFoundError, RepositoryError
from backend.app.scripts.seed import seed_demo
from backend.app.services import analysis_service, kelly_service as S
from backend.tests.test_scoring_service import _user


def test_demo_plan_gets_a_suggestion_with_defaults(db):
    uid, pid = seed_demo(db)
    d = S.get_kelly(db, uid, pid)
    assert d["assumptions"]["custom"] == [] and d["result"]["suggested"] == pytest.approx(0.7849, abs=1e-4)
    assert d["current_equity"] == pytest.approx(0.8) and d["years_to_goal"] > 0
    assert d["recommendation"]["category"] == "INVESTMENT" and len(d["sensitivity"]) == 6
    assert d["source_url"].startswith("https://")


def test_own_assumptions_are_saved_used_and_reset(db):
    uid, pid = seed_demo(db)
    S.save_assumptions(db, uid, pid, equity_return=0.08, equity_volatility=0.2, risk_free_rate=0.03)
    d = S.get_kelly(db, uid, pid)
    assert d["assumptions"]["custom"] == ["equity_return", "equity_volatility", "risk_free_rate"]
    assert d["result"]["full_kelly"] == pytest.approx(1.25) and d["result"]["suggested"] == pytest.approx(0.4375)
    S.reset_assumptions(db, uid, pid)
    assert S.get_assumptions(db, uid, pid)["custom"] == []
    S.reset_assumptions(db, uid, pid)                                                  # resetting twice is harmless


def test_a_value_equal_to_the_default_is_stored_as_default(db):
    uid, pid = seed_demo(db)
    S.save_assumptions(db, uid, pid, equity_return=0.1185, equity_volatility=0.2, risk_free_rate=0.0341)
    assert S.get_assumptions(db, uid, pid)["custom"] == ["equity_volatility"]


@pytest.mark.parametrize("bad", [{"equity_return": -0.01}, {"equity_return": 0.6}, {"equity_volatility": 0.0},
                                 {"equity_volatility": 1.5}, {"risk_free_rate": 0.25}, {"equity_return": float("nan")},
                                 {"equity_return": True}, {"risk_free_rate": "3"}])
def test_bad_assumptions_are_rejected(db, bad):
    uid, pid = seed_demo(db)
    vals = {"equity_return": 0.08, "equity_volatility": 0.2, "risk_free_rate": 0.03, **bad}
    with pytest.raises(RepositoryError):
        S.save_assumptions(db, uid, pid, **vals)
    assert S.get_assumptions(db, uid, pid)["custom"] == []


def test_another_user_cannot_read_or_change_my_assumptions(db):
    uid, pid = seed_demo(db)
    other = _user(db, 9)
    for call in (lambda: S.get_kelly(db, other.id, pid), lambda: S.get_assumptions(db, other.id, pid),
                 lambda: S.save_assumptions(db, other.id, pid, equity_return=0.08, equity_volatility=0.2, risk_free_rate=0.03),
                 lambda: S.reset_assumptions(db, other.id, pid)):
        with pytest.raises(NotFoundError):
            call()
    assert S.get_assumptions(db, uid, pid)["custom"] == []


def test_equity_share():
    assert S.equity_share([]) is None and S.equity_share([{"value": 0, "category": "EQUITIES"}]) is None
    assert S.equity_share([{"value": 300, "category": "equities"}, {"value": 100, "category": "FIXED_INCOME"}]) == 0.75


def test_kelly_does_not_change_the_analysis(db):
    uid, pid = seed_demo(db)
    before = analysis_service.run_analysis(db, uid, pid, force=True).to_dict()
    S.save_assumptions(db, uid, pid, equity_return=0.05, equity_volatility=0.3, risk_free_rate=0.03)
    S.get_kelly(db, uid, pid)
    after = analysis_service.run_analysis(db, uid, pid, force=True).to_dict()
    assert before["composite_score"] == after["composite_score"] and len(before["recommendations"]) == len(after["recommendations"])


def test_deleting_the_plan_removes_assumptions(db):
    from backend.app.models import KellyAssumptions
    from backend.app.repositories import portfolio_repository as pr
    uid, pid = seed_demo(db)
    S.save_assumptions(db, uid, pid, equity_return=0.08, equity_volatility=0.2, risk_free_rate=0.03)
    pr.delete_portfolio(db, uid, pid)
    db.commit()
    assert db.query(KellyAssumptions).count() == 0
