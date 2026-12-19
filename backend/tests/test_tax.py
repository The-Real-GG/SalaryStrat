"""Tax engine and data (Step 8): hand-worked figures, phase-outs, year choice, data integrity."""
import datetime

import pytest

from backend.app.financial_engine import tax as T
from backend.app.financial_engine import tax_data as D


def test_every_year_has_the_same_shape_and_a_source_for_each_group():
    keys = set(D.TAX_YEARS[2026])
    for year, d in D.TAX_YEARS.items():
        assert set(d) == keys, year
        assert set(d["sources"]) == {"brackets_and_standard_deduction", "retirement_limits", "hsa", "social_security_wage_base"}
        assert all(u.startswith("http") for u in d["sources"].values())
        for status in D.FILING_STATUSES:
            tops = d["bracket_tops"][status]
            assert len(tops) == len(D.BRACKET_RATES) - 1 and list(tops) == sorted(tops)
            lo, hi = d["roth_phase_out"][status]
            assert 0 < lo < hi
        assert d["verified"] >= "2026-12-19"[:4]


def test_published_2026_and_2027_figures():
    a, b = D.TAX_YEARS[2026], D.TAX_YEARS[2027]
    assert (a["k401_deferral"], a["ira_limit"], a["standard_deduction"]["single"]) == (24_500, 7_500, 16_100)
    assert (b["k401_deferral"], b["ira_limit"], b["standard_deduction"]["married_joint"]) == (25_500, 7_500, 33_200)
    assert (a["social_security_wage_base"], b["social_security_wage_base"]) == (184_500, 192_300)
    assert (a["hsa_self"], a["hsa_family"], b["hsa_self"], b["hsa_family"]) == (4_400, 8_750, 4_500, 9_000)
    assert b["roth_phase_out"]["single"] == (158_000, 173_000) and a["roth_phase_out"]["married_joint"] == (242_000, 252_000)


def test_federal_tax_hand_worked():
    # AP's published example: a married couple earning $100,000 with the 2026 standard deduction owes $7,640
    assert T.federal_income_tax(100_000 - 32_200, 2026, "married_joint") == 7_640
    # single, $60,000 gross 2026: taxable 43,900 -> 1,240 + 12% * 31,500 = 5,020
    assert T.federal_income_tax(43_900, 2026, "single") == 5_020
    # 2027 AP example: the same couple pays $7,504
    assert T.federal_income_tax(100_000 - 33_200, 2027, "married_joint") == pytest.approx(7_504, abs=1)
    assert T.federal_income_tax(0, 2026, "single") == 0
    assert T.federal_income_tax(-5, 2026, "single") == 0


def test_tax_never_decreases_and_is_continuous_across_brackets():
    prev = 0
    for income in range(0, 1_000_000, 997):
        t = T.federal_income_tax(income, 2026, "single")
        assert t >= prev
        prev = t
    for top in D.TAX_YEARS[2026]["bracket_tops"]["single"]:
        assert T.federal_income_tax(top + 1, 2026, "single") - T.federal_income_tax(top, 2026, "single") < 0.5


def test_marginal_rate_steps_at_the_bracket_edges():
    assert T.marginal_rate(0, 2026, "single") == 0.10
    assert T.marginal_rate(12_400, 2026, "single") == 0.12          # exactly at the top: next dollar is taxed higher
    assert T.marginal_rate(12_399, 2026, "single") == 0.10
    assert T.marginal_rate(10_000_000, 2026, "married_joint") == 0.37


def test_payroll_tax_caps_social_security_not_medicare():
    low = T.payroll_tax(50_000, 2026)
    assert low["social_security"] == 3_100 and low["medicare"] == 725
    high = T.payroll_tax(1_000_000, 2026)
    assert high["social_security"] == pytest.approx(184_500 * 0.062)
    assert high["medicare"] == pytest.approx(1_000_000 * 0.0145 + 800_000 * 0.009)
    assert T.payroll_tax(1_000_000, 2027)["social_security"] > high["social_security"]


def test_joint_household_is_taxed_on_combined_income_and_shares_add_up():
    est = T.estimate_take_home([90_000, 30_000], 2026, "married_joint")
    assert est.taxable_income == 120_000 - 32_200
    assert sum(est.federal_tax) == pytest.approx(T.federal_income_tax(est.taxable_income, 2026, "married_joint"), abs=0.02)
    assert est.federal_tax[0] == pytest.approx(3 * est.federal_tax[1], rel=0.01)
    solo = T.estimate_take_home([90_000], 2026, "single")
    joint_one = T.estimate_take_home([90_000], 2026, "married_joint")
    assert joint_one.take_home_annual[0] > solo.take_home_annual[0]          # married filing jointly pays less


def test_pretax_deferrals_lower_income_tax_but_not_payroll_tax():
    base = T.estimate_take_home([100_000], 2026, "single")
    deferred = T.estimate_take_home([100_000], 2026, "single", pretax=[10_000])
    assert deferred.payroll_tax == base.payroll_tax
    assert deferred.federal_tax[0] < base.federal_tax[0]
    assert deferred.take_home_annual[0] > base.take_home_annual[0] - 10_000     # costs less than $10k of spending money


def test_bad_inputs_are_refused():
    for bad in (lambda: T.estimate_take_home([1, 2], 2026, "single"), lambda: T.estimate_take_home([], 2026, "single"),
                lambda: T.estimate_take_home([1], 2026, "head_of_household"), lambda: T.estimate_take_home([1], 2026, "single", 0.5),
                lambda: T.federal_income_tax(float("nan"), 2026, "single"), lambda: T.federal_income_tax("x", 2026, "single"),
                lambda: T.year_data(1999), lambda: T.hsa_limit(2026, "bogus", [30])):
        with pytest.raises(T.TaxError):
            bad()


def test_year_choice_falls_back_with_a_note():
    assert T.choose_year(2026) == T.YearChoice(2026, 2026, False) and T.choose_year(2027).year == 2027
    future = T.choose_year(2031)
    assert (future.year, future.fallback) == (2027, True) and "2031" in future.note and "aren't published" in future.note
    past = T.choose_year(2020)
    assert past.year == 2026 and past.fallback
    assert T.choose_year(None, datetime.date(2027, 3, 1)).year == 2027
    assert T.choose_year(2026).note is None


def test_phase_out_rounding_and_floor():
    assert T.phase_out_limit(7_500, 150_000, 153_000, 168_000) == 7_500
    assert T.phase_out_limit(7_500, 168_000, 153_000, 168_000) == 0
    assert T.phase_out_limit(7_500, 160_500, 153_000, 168_000) == 3_750          # halfway
    assert T.phase_out_limit(7_500, 167_900, 153_000, 168_000) == 200            # floor of $200 while any room is left
    assert T.phase_out_limit(7_500, 160_000, 153_000, 168_000) == 4_000          # 4,000 exactly after rounding up to $10
    assert T.roth_ira_limit(2026, "single", 100_000, 55) == 8_600                 # catch-up added
    assert T.roth_ira_limit(2026, "married_joint", 300_000, 40) == 0


def test_limits_by_age_and_coverage():
    assert T.k401_limit(2026, 30) == 24_500 and T.k401_limit(2026, 55) == 32_500 and T.k401_limit(2026, 61) == 35_750
    assert T.k401_limit(2026, 64) == 32_500 and T.k401_limit(2027, 61) == 25_500 + 11_750 and T.k401_limit(2026, None) == 24_500
    assert T.hsa_limit(2026, "none", [30]) == 0 and T.hsa_limit(2026, "self", [30]) == 4_400
    assert T.hsa_limit(2026, "self", [56, 30]) == 5_400 and T.hsa_limit(2026, "family", [56, 57]) == 10_750
