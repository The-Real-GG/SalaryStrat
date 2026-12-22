"""Forecast service: plan numbers become inputs, overrides work, isolation, and nothing else moves."""
import numpy as np
import pytest

from backend.app.financial_engine import monte_carlo as M
from backend.app.repositories import portfolio_repository as portfolios
from backend.app.repositories.errors import NotFoundError, RepositoryError
from backend.app.scripts.seed import seed_demo
from backend.app.services import analysis_service, forecast_service as S
from backend.tests.test_scoring_service import _user


def _plan(db, uid, pid):
    return portfolios.load_full_portfolio(db, uid, pid)


def test_demo_plan_forecast_uses_the_plan_numbers(db):
    uid, pid = seed_demo(db)
    f = S.get_forecast(db, uid, pid)
    assert f["ready"] and f["result"].net_worth.shape[0] == M.DEFAULT_PATHS
    plan = _plan(db, uid, pid)
    assert f["inputs"].age == plan.user.age and f["inputs"].retirement_age == plan.target_retirement_age
    ov = S.engine_adapter.portfolio_overview(plan)
    assert f["today"][50] == pytest.approx(ov["net_worth"], abs=1.0)
    assert f["inputs"].cash == pytest.approx(ov["total_cash"]) and f["inputs"].invested == pytest.approx(ov["total_investments"])
    assert f["plan"]["own_contribution"] == pytest.approx(ov["monthly_investment_contributions"])
    assert f["inputs"].monthly_contribution >= ov["monthly_investment_contributions"]          # plus any employer match
    assert f["custom"] == []


def test_defaults_come_from_the_kelly_numbers_and_the_sourced_table(db):
    uid, pid = seed_demo(db)
    from backend.app.services import kelly_service
    f = S.get_forecast(db, uid, pid)
    k = kelly_service.get_assumptions(db, uid, pid)
    assert f["values"]["stock_return"] == k["equity_return"] and f["values"]["stock_volatility"] == k["equity_volatility"]
    assert f["values"]["cash_rate"] == k["risk_free_rate"]
    assert f["values"]["bond_return"] == M.BOND_RETURN and f["values"]["inflation"] == 0.025
    kelly_service.save_assumptions(db, uid, pid, equity_return=0.08, equity_volatility=0.2, risk_free_rate=0.03)
    assert S.get_forecast(db, uid, pid)["values"]["stock_return"] == 0.08          # an edited Kelly number carries over


def test_own_settings_are_saved_used_and_reset(db):
    uid, pid = seed_demo(db)
    S.save_assumptions(db, uid, pid, stock_return=0.06, retirement_age=60, monthly_contribution=2500.0, method="history")
    f = S.get_forecast(db, uid, pid)
    assert set(f["custom"]) == {"stock_return", "retirement_age", "monthly_contribution", "method"}
    assert f["inputs"].retirement_age == 60 and f["inputs"].monthly_contribution == 2500.0 and f["inputs"].method == "history"
    S.reset_assumptions(db, uid, pid)
    assert S.get_forecast(db, uid, pid)["custom"] == []


def test_a_value_equal_to_the_default_is_stored_as_default(db):
    uid, pid = seed_demo(db)
    base = S.get_assumptions(db, uid, pid)
    S.save_assumptions(db, uid, pid, inflation=base["inflation"], retirement_age=base["retirement_age"],
                       redirect_debt_payments=True, method="parametric")
    assert S.get_assumptions(db, uid, pid)["custom"] == []
    S.save_assumptions(db, uid, pid, redirect_debt_payments=False)
    assert S.get_assumptions(db, uid, pid)["custom"] == ["redirect_debt_payments"]


@pytest.mark.parametrize("bad", [dict(stock_return=0.9), dict(stock_return=float("nan")), dict(equity_share=1.2), dict(retirement_age=20),
                                 dict(retirement_age=99), dict(end_age=30), dict(monthly_contribution=-1), dict(method="x"),
                                 dict(retirement_age=True), dict(inflation="a"), dict(bogus=1), dict(redirect_debt_payments="yes")])
def test_bad_settings_are_rejected(db, bad):
    uid, pid = seed_demo(db)
    with pytest.raises(RepositoryError):
        S.save_assumptions(db, uid, pid, **bad)
    assert S.get_assumptions(db, uid, pid)["custom"] == []


def test_another_user_cannot_read_or_change_my_settings(db):
    uid, pid = seed_demo(db)
    other = _user(db, 2).id
    with pytest.raises(NotFoundError):
        S.get_forecast(db, other, pid)
    with pytest.raises(NotFoundError):
        S.save_assumptions(db, other, pid, inflation=0.03)
    with pytest.raises(NotFoundError):
        S.reset_assumptions(db, other, pid)


def test_a_plan_without_an_age_is_not_ready(db):
    uid, pid = seed_demo(db)
    plan = _plan(db, uid, pid)
    plan.user.age = None
    db.flush()
    f = S.get_forecast(db, uid, pid)
    assert not f["ready"] and "age" in f["problems"][0].lower() and "result" not in f


def test_settings_that_stop_making_sense_give_a_message_not_a_crash(db):
    uid, pid = seed_demo(db)
    S.save_assumptions(db, uid, pid, retirement_age=70)
    _plan(db, uid, pid).user.age = 80                                      # the person's age moved past it later
    db.flush()
    f = S.get_forecast(db, uid, pid)
    assert not f["ready"] and f["problems"]


def test_target_uses_the_four_percent_rule_and_other_income():
    assert S.target_nest_egg(60_000) == 1_500_000
    assert S.target_nest_egg(60_000, 20_000) == 1_000_000
    assert S.target_nest_egg(60_000, 70_000) is None


def test_employer_match_follows_the_retirement_analysis_rule():
    payload = {"annual_gross_income": 120_000, "retirement_accounts": [
        {"monthly_contribution": 500.0, "employer_match_rate": 0.5, "employer_match_cap": 0.06},
        {"monthly_contribution": 100.0, "employer_match_rate": 0.0, "employer_match_cap": 0.0}]}
    assert S.employer_match_monthly(payload) == pytest.approx(min(500, 600) * 0.5)


def test_at_age_readout_and_probability(db):
    uid, pid = seed_demo(db)
    f = S.get_forecast(db, uid, pid)
    age = f["inputs"].retirement_age
    out = S.forecast_at_age(f, age, target=f["target"])
    assert out["summary"][5] <= out["summary"][50] <= out["summary"][95]
    assert sum(b["share"] for b in out["bars"]) == pytest.approx(1.0)
    assert out["p_target"] == pytest.approx(M.probability_at_least(f["result"], age, f["target"]))
    assert S.forecast_at_age(f, age)["p_target"] is None


def test_forecast_is_reproducible_and_does_not_change_the_analysis(db):
    uid, pid = seed_demo(db)
    before = analysis_service.run_analysis(db, uid, pid, force=True).to_dict()
    a, b = S.get_forecast(db, uid, pid), S.get_forecast(db, uid, pid)
    assert np.array_equal(a["result"].net_worth, b["result"].net_worth)
    S.save_assumptions(db, uid, pid, stock_return=0.05)
    after = analysis_service.run_analysis(db, uid, pid, force=True).to_dict()
    assert before["composite_score"] == after["composite_score"] and len(before["recommendations"]) == len(after["recommendations"])


def test_deleting_the_plan_removes_the_settings(db):
    uid, pid = seed_demo(db)
    S.save_assumptions(db, uid, pid, inflation=0.03)
    db.commit()
    portfolios.delete_portfolio(db, uid, pid)
    from backend.app.models import ForecastAssumptions
    assert db.get(ForecastAssumptions, pid) is None
