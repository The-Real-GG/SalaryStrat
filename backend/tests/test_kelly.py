"""Kelly criterion engine: hand-calculated examples, caps, edge cases (pure)."""
import pytest

from backend.app.financial_engine import kelly as K


def test_full_kelly_matches_hand_calculation():
    assert K.kelly_fraction(0.10, 0.04, 0.20) == pytest.approx(1.5)                  # 0.06 / 0.04
    assert K.kelly_fraction(0.08, 0.03, 0.25) == pytest.approx(0.8)                  # 0.05 / 0.0625
    assert K.kelly_fraction(0.1185, 0.0341, 0.194) == pytest.approx(2.2425, abs=1e-4)
    assert K.kelly_fraction(0.03, 0.04, 0.2) < 0                                     # no edge


def test_discrete_kelly_examples():
    assert K.discrete_kelly(0.6, 1) == pytest.approx(0.2)                            # 60% coin, even money
    assert K.discrete_kelly(0.5, 2) == pytest.approx(0.25)                           # p - q/b = .5 - .25
    assert K.discrete_kelly(0.5, 1) == pytest.approx(0.0)
    assert K.discrete_kelly(0.4, 1) < 0
    assert K.example_bet() == {"win_probability": 0.6, "payout": 1.0, "kelly": 0.2}


def test_fraction_by_risk_and_caps():
    mod = K.suggest(0.10, 0.04, 0.20, "moderate")             # full 1.5 x 0.35 = 0.525
    assert mod.suggested == pytest.approx(0.525) and mod.limits == []
    cons = K.suggest(0.10, 0.04, 0.20, "conservative")        # 1.5 x 0.25
    assert cons.suggested == pytest.approx(0.375)
    agg = K.suggest(0.1185, 0.0341, 0.194, "aggressive")      # 2.2425 x 0.5 = 1.12 -> capped at 100%, no leverage
    assert agg.suggested == 1.0 and "leverage" in agg.limits
    assert cons.suggested < mod.suggested < K.suggest(0.10, 0.04, 0.20, "aggressive").suggested


def test_no_edge_gives_zero_not_a_short_position():
    r = K.suggest(0.03, 0.04, 0.2, "aggressive")
    assert r.suggested == 0.0 and r.limits == ["no_edge"] and r.full_kelly < 0


@pytest.mark.parametrize("years,ceiling", [(None, 1.0), (0, 0.4), (5, 0.4), (5.5, 0.6), (10, 0.6), (15, 0.8), (15.5, 1.0), (40, 1.0)])
def test_horizon_ceiling_boundaries(years, ceiling):
    assert K.horizon_ceiling(years) == ceiling


def test_short_horizon_limits_the_share():
    r = K.suggest(0.1185, 0.0341, 0.194, "aggressive", years_to_goal=4)
    assert r.suggested == 0.4 and "horizon" in r.limits
    assert K.suggest(0.1185, 0.0341, 0.194, "conservative", years_to_goal=40).suggested == pytest.approx(0.5606, abs=1e-4)


def test_extreme_inputs_stay_between_zero_and_one():
    for mu, r, s in [(0.5, 0.0, 0.02), (0.0, 0.2, 1.0), (0.5, 0.2, 0.02), (0.0, 0.0, 1.0)]:
        for risk in K.FRACTIONS:
            for years in (None, 0, 3, 50):
                assert 0.0 <= K.suggest(mu, r, s, risk, years).suggested <= 1.0


@pytest.mark.parametrize("args", [(0.1, 0.03, 0), (0.1, 0.03, -0.2), (float("nan"), 0.03, 0.2), (0.1, True, 0.2), ("a", 0.03, 0.2)])
def test_bad_inputs_are_rejected(args):
    with pytest.raises(K.KellyError):
        K.kelly_fraction(*args)
    with pytest.raises(K.KellyError):
        K.suggest(0.1, 0.03, 0.2, "daring")
    with pytest.raises(K.KellyError):
        K.discrete_kelly(1.5, 1)


def test_multi_asset_matches_the_single_asset_formula_when_uncorrelated():
    f = K.multi_asset_kelly([0.08, 0.06], 0.02, [[0.04, 0.0], [0.0, 0.09]])           # 0.06/0.04 = 1.5, 0.04/0.09 = .444
    assert f[0] / f[1] == pytest.approx(1.5 / (0.04 / 0.09), rel=1e-6) and sum(f) == pytest.approx(1.0)
    short = K.multi_asset_kelly([0.08, 0.06], 0.02, [[0.04, 0.0], [0.0, 0.09]], allow_short=True)
    assert short == pytest.approx([1.5, 0.4444444], rel=1e-5)
    assert K.multi_asset_kelly([0.01], 0.02, [[0.04]]) == [0.0]                       # no edge, no short
    with pytest.raises(K.KellyError):
        K.multi_asset_kelly([0.08, 0.06], 0.02, [[0.04, 0.0]])
    with pytest.raises(K.KellyError):
        K.multi_asset_kelly([0.08, 0.06], 0.02, [[0.04, 0.05], [0.05, 0.04]])        # not positive definite


def test_sensitivity_moves_with_the_return():
    rows = K.sensitivity(0.1185, 0.0341, 0.194, "moderate", 30)
    shares = [r["suggested"] for r in rows]
    assert shares == sorted(shares) and len(rows) == 6 and rows[4]["shift"] == 0 and rows[4]["suggested"] == pytest.approx(0.7849, abs=1e-4)
    assert next(r for r in rows if r["shift"] == -0.01)["suggested"] == pytest.approx(0.6919, abs=1e-4)


def test_recommendation_text_and_priority():
    res = K.suggest(0.1185, 0.0341, 0.194, "moderate", 30)                            # 78%
    above = K.recommendation(res, 0.95)
    assert above["priority"] == 3 and "Above" in above["title"]
    assert K.recommendation(res, 0.40)["priority"] == 4 and "Below" in K.recommendation(res, 0.40)["title"]
    inline = K.recommendation(res, 0.80)
    assert "in line" in inline["title"].lower()
    none = K.recommendation(res, None)
    assert "Add Your Holdings" in none["title"]
    for rec in (above, inline, none):
        assert "maximises long-run growth" in rec["action_description"] and "aggressive" in rec["action_description"]
        assert rec["category"] == "INVESTMENT" and rec["target_monthly_allocation"] == 0 and rec["monthly_need"] == 0
    assert K.recommendation(res, 0.88)["priority"] == 4                                # exactly inside the 10-point band


def test_defaults_are_sourced():
    assert K.DEFAULTS == {"equity_return": 0.1185, "equity_volatility": 0.194, "risk_free_rate": 0.0341}
    assert K.ASSUMPTION_URL.startswith("https://") and "1928-2025" in K.ASSUMPTION_SOURCE
