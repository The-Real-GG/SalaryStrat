"""Verified scoring methods: the CFPB Financial Well-Being scale and the benchmark scorecard (pure engine)."""
import pytest

from backend.app.financial_engine import verified_scores as V

FULL = dict(annual_gross=120_000, age=40, essential_monthly=4000, liquid_savings=12_000, housing_monthly=2800,
            other_debt_payments_monthly=800, retirement_contrib_monthly=1500, retirement_balance=360_000)


def test_cfpb_table_is_complete_and_never_decreasing():
    assert sorted(V.CFPB_TABLE) == list(range(41))
    for col in (0, 1):
        scores = [V.CFPB_TABLE[t][col] for t in range(41)]
        assert scores == sorted(scores) and scores[0] == 14
    assert all(old >= young for young, old in V.CFPB_TABLE.values())
    assert V.CFPB_TABLE[25] == (56, 60)                                      # checked against the CFPB worksheet


def test_items_score_forward_and_reverse():
    assert [V.cfpb_item_value(0, c) for c in range(5)] == [4, 3, 2, 1, 0]   # "I could handle..." Completely = 4
    assert [V.cfpb_item_value(2, c) for c in range(5)] == [0, 1, 2, 3, 4]   # reverse: "never have the things I want"
    assert [V.cfpb_item_value(7, c) for c in range(5)] == [4, 3, 2, 1, 0]   # "money left over" Always = 4
    assert [V.cfpb_item_value(9, c) for c in range(5)] == [0, 1, 2, 3, 4]   # "finances control my life" Always = 0
    with pytest.raises(V.ScoreError):
        V.cfpb_item_value(0, 5)
    with pytest.raises(V.ScoreError):
        V.cfpb_item_value(0, True)


def test_cfpb_totals_at_the_extremes_and_middle():
    worst = [4, 4, 0, 4, 0, 0, 0, 4, 0, 0]
    best = [0, 0, 4, 0, 4, 4, 4, 0, 4, 4]
    assert (V.score_cfpb(worst, 30).total, V.score_cfpb(worst, 30).score) == (0, 14)
    assert (V.score_cfpb(best, 30).total, V.score_cfpb(best, 30).score) == (40, 86)
    assert V.score_cfpb(best, 70).score == 95
    assert V.score_cfpb([2] * 10, 30).score == 50 and V.score_cfpb([2] * 10, 30).total == 20


@pytest.mark.parametrize("age,group", [(18, "18-61"), (61, "18-61"), (62, "62+"), (90, "62+")])
def test_cfpb_age_groups(age, group):
    assert V.score_cfpb([1] * 10, age).age_group == group


@pytest.mark.parametrize("age", [None, 17, 0, 121, True, "40", 40.5])
def test_cfpb_rejects_a_missing_or_invalid_age(age):
    with pytest.raises(V.ScoreError):
        V.score_cfpb([1] * 10, age)


@pytest.mark.parametrize("choices", [[], [1] * 9, [1] * 11, [1] * 9 + [None], [1] * 9 + [5], [1] * 9 + [-1], "1111111111", None])
def test_cfpb_requires_ten_valid_answers(choices):
    with pytest.raises(V.ScoreError):
        V.score_cfpb(choices, 40)


def test_every_benchmark_has_a_source_and_published_text():
    assert set(V.BENCHMARKS) == {"emergency", "housing", "debt", "retire_rate", "retire_multiple"}
    for b in V.BENCHMARKS.values():
        assert b.url.startswith("https://") and b.source and b.published and b.interpretation and b.target


@pytest.mark.parametrize("age,expected", [(24, None), (25, 0.0), (30, 1.0), (35, 2.0), (40, 3.0), (45, 4.0), (50, 6.0),
                                          (60, 8.0), (67, 10.0), (80, 10.0)])
def test_milestones(age, expected):
    assert V.milestone_multiple(age) == expected


def test_full_inputs_score_every_ratio_and_cite_sources():
    r = V.score_benchmark(FULL)
    assert r.unscored == {} and len(r.ratios) == 5
    assert r.ratio("emergency").score == 100.0 and r.ratio("emergency").value == 3.0       # exactly 3 months
    assert r.ratio("housing").score == 100.0                                               # 28.0% exactly
    assert r.ratio("debt").score == 100.0                                                  # 36.0% exactly
    assert r.ratio("retire_rate").score == 100.0                                           # 15.0% exactly
    assert r.ratio("retire_multiple").score == 100.0                                       # 3.0x at 40
    assert r.score == 100.0 and r.grade == "Excellent"
    assert all(x.url and x.source for x in r.ratios)


def test_just_past_each_boundary_the_score_drops():
    over = V.score_benchmark({**FULL, "housing_monthly": 2900, "liquid_savings": 11_000,
                              "retirement_contrib_monthly": 1400})
    assert over.ratio("debt").score < 100 and over.ratio("housing").score < 100 and over.ratio("emergency").score < 100 and over.ratio("retire_rate").score < 100
    assert V.score_benchmark({**FULL, "housing_monthly": 5600, "other_debt_payments_monthly": 0}).ratio("housing").score == 0.0
    assert V.score_benchmark({**FULL, "liquid_savings": 0}).ratio("emergency").score == 0.0
    assert V.score_benchmark({**FULL, "liquid_savings": 100_000}).ratio("emergency").score == 100.0


def test_missing_data_is_unscored_not_zero():
    r = V.score_benchmark({"annual_gross": 100_000, "age": 35, "liquid_savings": 5000})
    assert r.ratio("emergency").score is None and "essential" in r.unscored["emergency"]
    assert set(r.unscored) == {"emergency", "housing", "debt", "retire_rate", "retire_multiple"}
    assert r.score is None and r.grade is None
    partial = V.score_benchmark({"annual_gross": 100_000, "essential_monthly": 3000, "liquid_savings": 9000})
    assert partial.score == 100.0 and set(partial.unscored) == {"housing", "debt", "retire_rate", "retire_multiple"}
    assert V.score_benchmark({}).score is None


def test_under_25_retirement_multiple_is_unscored():
    r = V.score_benchmark({**FULL, "age": 24})
    assert r.ratio("retire_multiple").score is None and "25" in r.unscored["retire_multiple"]
    assert r.ratio("retire_rate").score == 100.0


@pytest.mark.parametrize("bad", [{"annual_gross": -1}, {"liquid_savings": float("nan")}, {"housing_monthly": "2000"},
                                 {"retirement_balance": True}, {"age": 0}, {"age": 200}, {"age": 30.5}])
def test_bad_inputs_are_rejected(bad):
    with pytest.raises(V.ScoreError):
        V.score_benchmark({**FULL, **bad})


@pytest.mark.parametrize("score,band", [(None, "unscored"), (74.9, "ok"), (75, "strong"), (50, "ok"), (49.9, "weak"), (0, "weak")])
def test_bands(score, band):
    assert V.band(score) == band
