"""Budget arithmetic (Step 7): pure functions, no database."""
import pytest

from backend.app.models import choices as C
from backend.app.services import budget as B
from backend.app.services.budget import Line, Targets, check_targets, monthly_amount, observations, summarize


@pytest.mark.parametrize("amount, frequency, expected", [
    (1200, "monthly", 1200), (100, "weekly", 433.33), (500, "biweekly", 1083.33), (300, "quarterly", 100),
    (600, "semiannual", 100), (1200, "annual", 100), (0, "weekly", 0)])
def test_every_frequency_becomes_a_monthly_cost(amount, frequency, expected):
    assert monthly_amount(amount, frequency) == expected


def test_unknown_frequency_is_a_programming_error():
    with pytest.raises(ValueError):
        monthly_amount(10, "daily")


def test_dropdown_lists_match_what_the_arithmetic_understands():
    assert C.values(C.EXPENSE_FREQUENCY_CHOICES) == set(B.FREQUENCIES_PER_YEAR)
    assert C.values(C.EXPENSE_CATEGORY_CHOICES) == set(B.CATEGORY_DEFAULTS) == set(B.CATEGORY_NAMES)
    assert {b for b, _ in B.CATEGORY_DEFAULTS.values()} == set(C.values(C.BUDGET_BUCKET_CHOICES))
    assert {k for _, k in B.CATEGORY_DEFAULTS.values()} == set(C.values(C.EXPENSE_KIND_CHOICES))
    assert {c for c, (b, _) in B.CATEGORY_DEFAULTS.items() if b == "need"} == set(B.NEED_CATEGORIES)


@pytest.mark.parametrize("parts, ok", [((.5, .3, .2), True), ((.6, .2, .2), True), ((1, 0, 0), True), ((.5, .3, .3), False),
                                       ((.5, .3, .1), False), ((-.1, .6, .5), False), ((1.2, -.1, -.1), False),
                                       ((None, .5, .5), False)])
def test_targets_must_each_be_a_share_and_add_up_to_100_percent(parts, ok):
    if ok:
        assert check_targets(*parts) == Targets(*[round(p, 4) for p in parts])
    else:
        with pytest.raises(ValueError):
            check_targets(*parts)


LINES = [Line("Rent", "housing", "need", "fixed", 1800), Line("Groceries", "food", "need", "flexible", 600),
         Line("Dining out", "entertainment", "want", "flexible", 900)]


def test_the_split_adds_up_and_debts_count_as_needs():
    s = summarize(LINES, debt_minimums=300, take_home=5000, planned_savings=200)
    assert (s.needs_items, s.debt_minimums, s.needs, s.wants, s.leftover) == (2400, 300, 2700, 900, 1400)
    assert s.needs + s.wants + s.leftover == s.take_home
    assert (s.fixed, s.flexible) == (2100, 1500)                    # rent + debt minimums, groceries + dining
    assert s.fixed_share == pytest.approx(0.42)
    assert s.by_category == {"housing": 1800, "food": 600, "entertainment": 900}
    assert s.planned_savings == 200 and not s.overspent
    needs, wants, savings = s.buckets
    assert (needs.status, wants.status, savings.status) == ("over", "ok", "ok")
    assert needs.share == pytest.approx(0.54) and needs.target_amount == 2500 and needs.gap == 200
    assert savings.amount == 1400 and savings.gap == 400                                 # 1,400 saved vs a 1,000 target


def test_lifestyle_budget_is_what_is_left_for_wants_after_the_savings_target():
    s = summarize(LINES, 300, 5000)
    assert s.lifestyle_budget == 1300 and s.wants_headroom == 400                         # 5,000 - 2,700 - 1,000
    tight = summarize(LINES, 300, 3000)
    assert tight.lifestyle_budget == 0 and tight.wants_headroom == -900


def test_overspending_and_missing_income_are_handled():
    over = summarize(LINES, 300, 3000)
    assert over.overspent and over.leftover == -600 and over.bucket("savings").amount == 0
    assert over.bucket("savings").status == "short"
    none = summarize(LINES, 300, 0)
    assert not none.has_income and none.fixed_share is None
    assert all(b.status == "no_income" and b.share is None for b in none.buckets)
    assert summarize([], 0, 0).leftover == 0


def test_a_custom_target_changes_the_comparison():
    s = summarize(LINES, 300, 5000, Targets(.6, .2, .2))
    assert s.bucket("needs").status == "ok" and s.bucket("wants").target_amount == 1000


def test_half_a_point_of_slack_either_way_counts_as_on_target():
    on = summarize([Line("x", "housing", "need", "fixed", 2510)], 0, 5000)              # 50.2%
    assert on.bucket("needs").status == "ok"
    off = summarize([Line("x", "housing", "need", "fixed", 2540)], 0, 5000)             # 50.8%
    assert off.bucket("needs").status == "over"


def test_observations_say_what_matters_in_plain_words():
    text = " ".join(observations(summarize(LINES, 300, 5000)))
    assert "Needs take 54%" in text and "$200 a month above target" in text and "meets your 20% savings target" in text
    assert "lifestyle budget is $1,300" in text and "$400 under it" in text
    over = " ".join(observations(summarize(LINES, 300, 3000)))
    assert "$600 a month more than you take home" in over
    assert "left" not in over                                                          # no "you have $0 left" noise
    assert observations(summarize(LINES, 300, 0)) == ["Add your income on the Income tab to see how your spending "
                                                      "compares with your targets."]
    heavy = " ".join(observations(summarize([Line("Rent", "housing", "need", "fixed", 3400)], 0, 5000)))
    assert "Fixed costs" in heavy and "68%" in heavy
