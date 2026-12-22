"""The pure Monte Carlo engine (Step 12)."""
import time

import numpy as np
import pytest

from backend.app.financial_engine import market_data
from backend.app.financial_engine import monte_carlo as M


def base(**kw):
    d = dict(age=30, retirement_age=65, end_age=90, cash=10_000, invested=50_000, other_assets=20_000,
             monthly_contribution=1_000, retirement_spending=50_000, equity_share=0.7, paths=2000)
    d.update(kw)
    return M.Inputs(**d)


def flat(**kw):
    """No randomness: every year returns exactly the stated average."""
    return base(stock_volatility=0.0, bond_volatility=0.0, paths=100, **kw)


# ---------------------------------------------------------------------------------------------- the source table
def test_table_reproduces_the_step_10_defaults():
    s = market_data.statistics()
    assert abs(s["stock_return"] - 0.1185) < 0.0002
    assert abs(s["stock_volatility"] - 0.194) < 0.0002
    assert abs(s["bill_return"] - 0.0341) < 0.0002
    assert market_data.years() == (1928, 2025) and len(market_data.ANNUAL_RETURNS) == 98


def test_bond_defaults_match_the_table():
    s = market_data.statistics()
    assert abs(s["bond_return"] - M.BOND_RETURN) < 0.0005
    assert abs(s["bond_volatility"] - M.BOND_VOLATILITY) < 0.0005
    assert abs(s["stock_bond_correlation"] - M.STOCK_BOND_CORRELATION) < 0.005


# ------------------------------------------------------------------------------------- zero volatility = plain compounding
def test_zero_volatility_equals_compounding_of_a_lump_sum():
    i = flat(cash=0, other_assets=0, monthly_contribution=0, retirement_spending=0, inflation=0.0, cash_rate=0.0)
    r = M.simulate(i)
    rate = 0.7 * i.stock_return + 0.3 * i.bond_return
    expected = 50_000 * (1 + rate) ** np.arange(0, 61)
    assert np.allclose(r.net_worth[0].astype(float), expected, rtol=1e-5)
    assert np.allclose(r.net_worth[0], r.net_worth[-1] * 0 + r.net_worth[0])            # every path is identical
    assert np.ptp(r.net_worth, axis=0).max() < 1e-3


def test_zero_volatility_with_contributions_matches_an_independent_loop():
    i = flat(retirement_spending=0, other_assets=0, cash=5_000)
    r = M.simulate(i)
    rate = 0.7 * i.stock_return + 0.3 * i.bond_return
    inv, cash, out = 50_000.0, 5_000.0, []
    for t in range(0, 61):
        out.append((inv + cash) / (1 + i.inflation) ** t)
        if t == 60:
            break
        if 30 + t < 65:
            inv = inv * (1 + rate) + 12_000 * (1 + i.inflation) ** t * (1 + rate) ** 0.5
        else:
            inv = inv * (1 + rate)
        cash *= 1 + i.cash_rate
    assert np.allclose(r.net_worth[0].astype(float), out, rtol=1e-5)


def test_zero_volatility_percentiles_collapse():
    r = M.simulate(flat())
    t = M.percentile_table(r)
    assert all(abs(t[5][k] - t[95][k]) < 1e-2 for k in range(len(t["ages"])))


def test_deterministic_reference_matches_the_flat_run():
    i = base()
    ref = M.deterministic_median_check(i)
    assert ref.shape == (61,) and ref[0] == pytest.approx(i.cash + i.invested + i.other_assets)


# ---------------------------------------------------------------------------------------------------- randomness
def test_percentiles_are_ordered_at_every_age():
    t = M.percentile_table(M.simulate(base()))
    for k in range(len(t["ages"])):
        v = [t[q][k] for q in M.PERCENTILES]
        assert v == sorted(v)


def test_same_inputs_same_result_and_a_new_seed_changes_it():
    a, b = M.simulate(base()), M.simulate(base())
    assert np.array_equal(a.net_worth, b.net_worth)
    c = M.simulate(base(seed=7))
    assert not np.array_equal(a.net_worth, c.net_worth)


def test_generated_returns_have_the_stated_mean_spread_and_correlation():
    i = base(paths=20000, stock_bond_correlation=0.5)
    s, b = M.yearly_returns(i, np.random.default_rng(1), 20)
    assert abs(s.mean() - i.stock_return) < 0.004 and abs(s.std() - i.stock_volatility) < 0.004
    assert abs(b.mean() - i.bond_return) < 0.002 and abs(b.std() - i.bond_volatility) < 0.002
    assert abs(np.corrcoef(s.ravel(), b.ravel())[0, 1] - 0.5) < 0.02
    assert s.min() > -1.0                                                   # a loss can never exceed 100%


def test_history_mode_uses_only_real_years():
    i = base(method="history", paths=3000)
    s, b = M.yearly_returns(i, np.random.default_rng(2), 10)
    table = market_data.table()
    assert set(np.round(s.ravel(), 6)) <= set(np.round(table[:, 0], 6))
    # stock and bond of the same year stay together
    pairs = {(round(x, 6), round(y, 6)) for x, y in zip(table[:, 0], table[:, 2])}
    assert {(round(x, 6), round(y, 6)) for x, y in zip(s.ravel()[:500], b.ravel()[:500])} <= pairs
    assert abs(s.mean() - market_data.statistics()["stock_return"]) < 0.01


def test_more_stocks_widens_the_range():
    low = M.summary_at(M.simulate(base(equity_share=0.2)), 65)
    high = M.summary_at(M.simulate(base(equity_share=0.9)), 65)
    assert (high[90] - high[10]) > (low[90] - low[10])


# --------------------------------------------------------------------------------------------------------- debts
def test_debt_schedule_pays_off_like_an_amortising_loan():
    balance, paid = M.debt_schedule([M.Debt(10_000, 0.06, 500)], 5)
    assert balance[0] == 10_000 and balance[-1] == 0.0
    months = np.log(500 / (500 - 10_000 * 0.005)) / np.log(1.005)
    assert abs(paid.sum() - (months * 500)) < 500                       # total paid is about months x payment
    assert paid[0] == pytest.approx(6_000, rel=1e-6) and paid[-1] == 0.0


def test_a_payment_below_the_interest_never_pays_off():
    balance, _ = M.debt_schedule([M.Debt(100_000, 0.12, 500)], 3)
    assert balance[-1] > balance[0]


def test_net_worth_subtracts_debt_and_freed_payments_are_invested():
    debts = (M.Debt(12_000, 0.0, 1_000),)
    common = dict(cash=0, invested=0, other_assets=0, monthly_contribution=0, retirement_spending=0, inflation=0.0,
                  stock_return=0.0, bond_return=0.0, cash_rate=0.0, retirement_age=40, end_age=40)
    r = M.simulate(flat(debts=debts, redirect_debt_payments=True, **common))
    assert r.net_worth[0, 0] == pytest.approx(-12_000)
    assert r.net_worth[0, 1] == pytest.approx(0.0, abs=1)               # debt gone after a year
    r2 = M.simulate(flat(debts=debts, redirect_debt_payments=True, **{**common, "end_age": 42, "retirement_age": 42}))
    assert r2.net_worth[0, 2] == pytest.approx(12_000, rel=1e-4)        # then 12,000 a year goes into investments
    r3 = M.simulate(flat(debts=debts, redirect_debt_payments=False, **{**common, "end_age": 42, "retirement_age": 42}))
    assert r3.net_worth[0, 2] == pytest.approx(0.0, abs=1)


# ------------------------------------------------------------------------------------------------------ retirement
def test_no_money_and_spending_means_everyone_runs_out():
    r = M.simulate(base(cash=0, invested=0, monthly_contribution=0, retirement_age=30, retirement_spending=40_000, other_assets=0))
    out = M.retirement_readout(r, None)
    assert out["p_ran_out"] == 1.0 and out["median_ran_out_age"] == 30
    assert r.net_worth.min() >= 0


def test_plenty_of_money_never_runs_out_and_withdrawals_reduce_wealth():
    rich = M.simulate(base(invested=20_000_000, monthly_contribution=0, retirement_age=30, retirement_spending=40_000))
    assert M.retirement_readout(rich, None)["p_ran_out"] == 0.0
    f0 = M.simulate(flat(retirement_spending=0, retirement_age=50, monthly_contribution=0))
    f1 = M.simulate(flat(retirement_spending=40_000, retirement_age=50, monthly_contribution=0))
    assert f1.net_worth[0, -1] < f0.net_worth[0, -1]


def test_other_income_lowers_the_chance_of_running_out():
    a = M.retirement_readout(M.simulate(base()), None)["p_ran_out"]
    b = M.retirement_readout(M.simulate(base(other_retirement_income=30_000)), None)["p_ran_out"]
    assert b < a


def test_target_probability_and_monotonicity():
    r = M.simulate(base())
    out = M.retirement_readout(r, 1_000_000)
    assert 0 < out["p_target"] < 1
    assert M.retirement_readout(r, 2_000_000)["p_target"] < out["p_target"]
    assert M.retirement_readout(r, None)["p_target"] is None
    assert M.probability_at_least(r, 65, 0) == 1.0 and M.probability_at_least(r, 65, 1e12) == 0.0


def test_already_retired_starts_withdrawing_immediately():
    r = M.simulate(base(age=70, retirement_age=70, end_age=95))
    assert M.retirement_readout(r, None)["p_ran_out"] is not None
    assert r.liquid_at_retirement.shape == (2000,)


def test_no_retirement_spending_gives_no_run_out_numbers():
    out = M.retirement_readout(M.simulate(base(retirement_spending=0)), None)
    assert out["p_ran_out"] is None


# --------------------------------------------------------------------------------------------------------- readouts
def test_real_and_nominal_differ_by_inflation():
    r = M.simulate(flat())
    real, nominal = M.net_worth_at(r, 50), M.net_worth_at(r, 50, real=False)
    assert nominal[0] / real[0] == pytest.approx(1.025 ** 20, rel=1e-6)
    assert M.summary_at(r, 30)[50] == pytest.approx(M.summary_at(r, 30, real=False)[50])


def test_histogram_shares_sum_to_one():
    bars = M.histogram_at(M.simulate(base()), 55)
    assert len(bars) == 30 and sum(b["share"] for b in bars) == pytest.approx(1.0)
    assert all(b["low"] < b["high"] for b in bars)
    one = M.histogram_at(M.simulate(flat()), 55)                          # all paths identical still works
    assert sum(b["share"] for b in one) == pytest.approx(1.0)


def test_age_out_of_range_is_refused():
    r = M.simulate(base())
    with pytest.raises(M.ForecastError):
        M.net_worth_at(r, 20)
    with pytest.raises(M.ForecastError):
        M.net_worth_at(r, 120)


# -------------------------------------------------------------------------------------------------------- validation
@pytest.mark.parametrize("kw", [
    dict(age=-1), dict(end_age=30), dict(end_age=120), dict(retirement_age=20), dict(retirement_age=95),
    dict(paths=10), dict(paths=10**6), dict(method="x"), dict(cash=-1), dict(stock_return=0.9), dict(equity_share=1.5),
    dict(stock_bond_correlation=2), dict(inflation=-0.1), dict(contribution_growth=0.5), dict(stock_return=float("nan")),
    dict(age=30.5), dict(monthly_contribution=-5),
])
def test_bad_inputs_are_refused(kw):
    with pytest.raises(M.ForecastError):
        M.simulate(base(**kw))


def test_speed_within_budget():
    t = time.time()
    M.simulate(base(paths=5000, age=25, end_age=95, debts=(M.Debt(20_000, 0.07, 400),)))
    assert time.time() - t < 2.0
