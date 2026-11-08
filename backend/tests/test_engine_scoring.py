"""
Tests for the scoring-logic fixes in the financial engine. Expected values are worked out by hand
in the comments; nothing here calls the database.
"""
import json
import math
import random

import pytest

from backend.app.financial_engine import debt_analysis as debt
from backend.app.financial_engine import emergency_fund as ef
from backend.app.financial_engine import financial_health as fh
from backend.app.financial_engine import insurance_analysis as ins
from backend.app.financial_engine import investment_analysis as inv
from backend.app.financial_engine import retirement_analysis as ret
from backend.app.financial_engine.recommendations import generate_recommendations
from backend.app.services.analysis_service import json_safe

BASE = {"age": 32, "net_monthly_income": 5800, "monthly_expenses": 4000, "annual_gross_income": 90000,
        "current_liquid_savings": 24000, "has_health_coverage": True}


def health(**over):
    return fh.calculate_financial_health({**BASE, **over})


def plan(**over):
    return generate_recommendations(health(**over))


def titles(p):
    return [a["title"] for a in p["action_plan"]]


# ---------------------------------------------------------------- emergency fund target
def test_emergency_target_is_automatic_by_job_stability():
    for stability, months in [("STABLE", 6.0), ("VARIABLE", 7.5), ("FREELANCE", 9.0)]:
        r = ef.calculate_emergency_fund_metrics(10000, 2000, target_months=None, job_stability=stability)
        assert r["target_months"] == months and r["target_amount"] == 2000 * months
        assert r["target_source"].startswith("Recommended")


def test_explicit_target_is_respected_even_when_it_equals_the_old_default_of_six():
    """Regression: a user-chosen 6 months used to be silently replaced for freelancers."""
    r = ef.calculate_emergency_fund_metrics(10000, 2000, target_months=6.0, job_stability="FREELANCE")
    assert r["target_months"] == 6.0 and r["target_source"] == "Your own target"
    assert r["target_below_recommended"] is True and r["recommended_months"] == 9.0


# ------------------------------------------------------------------------ debt: DTI basis
def test_dti_uses_gross_income_when_given():
    d = [debt.DebtItem("Loan", 10000, 0.05, 1500)]
    on_gross = debt.analyze_debts(d, net_monthly_income=5000, gross_monthly_income=7500)
    on_net = debt.analyze_debts(d, net_monthly_income=5000)
    assert on_gross["dti_ratio"] == 0.2 and on_gross["dti_basis"] == "gross" and on_gross["dti_status"] == "Low Risk"
    assert on_net["dti_ratio"] == 0.3 and on_net["dti_basis"] == "net"


def test_debt_score_curve():
    # 100 up to 10% DTI, straight line to 0 at 50%
    for dti, expected in [(0.0, 100), (0.10, 100), (0.30, 50), (0.50, 0), (0.80, 0)]:
        assert fh.score_debt({"dti_ratio": dti}) == pytest.approx(expected, abs=0.1)


def test_toxic_debt_penalty_scales_with_size():
    tiny = fh.score_debt({"dti_ratio": 0.0, "has_high_interest_debt": True, "toxic_balance_pct_of_income": 0.002})
    mid = fh.score_debt({"dti_ratio": 0.0, "has_high_interest_debt": True, "toxic_balance_pct_of_income": 0.05})
    big = fh.score_debt({"dti_ratio": 0.0, "has_high_interest_debt": True, "toxic_balance_pct_of_income": 0.40})
    assert (tiny, mid, big) == (95.0, 85.0, 70.0)     # penalties of 5 (floor), 15, 30 (cap)


def test_debt_that_cannot_be_paid_off_is_flagged_and_penalised():
    r = debt.analyze_debts([debt.DebtItem("Card", 20000, 0.25, 50)], 4000, gross_monthly_income=5000)
    assert r["has_unpayable_debt"] and r["unpayable_debts"][0]["payment_gap"] == pytest.approx(366.67, abs=0.01)
    assert fh.score_debt(r) < 100 - 30 + 0.1            # full 30 point penalty (DTI itself is only 1%)


# -------------------------------------------------------------- clamping, unscored, weights
def test_overspending_scores_zero_not_negative():
    r = health(monthly_expenses=7000)                    # spending $1,200 more than take-home
    assert r["health_summary"]["sub_scores"]["savings"] == 0.0
    assert all(0 <= v <= 100 for v in r["health_summary"]["sub_scores"].values())


def test_no_investments_is_unscored_not_zero_and_composite_reweights():
    s = health()["health_summary"]
    assert "investment" not in s["sub_scores"] and "investment" in s["unscored"]
    weights = {c: fh.DEFAULT_CATEGORY_WEIGHTS[c] for c in s["sub_scores"]}
    expected = sum(s["sub_scores"][c] * weights[c] for c in weights) / sum(weights.values())
    assert s["composite_score"] == pytest.approx(expected, abs=0.05)
    assert sum(s["weights_used"].values()) == pytest.approx(1.0, abs=0.001)


def test_custom_weights_need_not_sum_to_one():
    scores = {"emergency": 100.0, "debt": 0.0}
    assert fh.calculate_composite_score(scores, {"emergency": 3, "debt": 1}) == 75.0     # (300+0)/4
    assert fh.calculate_composite_score(scores, {"emergency": 0.3, "debt": 0.1}) == 75.0


def test_bottleneck_is_the_category_costing_most_points():
    scores = {"debt": 80.0, "investment": 20.0}
    # the lowest score is investment (a 5% weight area); debt (25%) actually costs more composite points
    assert min(scores, key=scores.get) == "investment"
    assert fh.identify_primary_bottleneck(scores) == "Debt Service & Leverage"
    lost = fh.calculate_points_lost(scores)
    assert lost["debt"] > lost["investment"]


def test_bottleneck_none_when_perfect():
    assert fh.identify_primary_bottleneck({"debt": 100.0, "savings": 100.0}) == "None"


# ------------------------------------------------------------------------------ insurance
def test_life_insurance_without_dependents_does_not_demand_income_replacement():
    solo_with_debt = ins.calculate_life_insurance_need(100000, num_dependents=0, consumer_debt=8000)
    assert solo_with_debt["target_coverage"] == 8000            # debts only (was $1,008,000)
    solo_clean = ins.calculate_life_insurance_need(100000)
    assert solo_clean["target_coverage"] == 0 and solo_clean["shortfall"] == 0
    parent = ins.calculate_life_insurance_need(100000, num_dependents=2, consumer_debt=8000, education_fund_goal=50000)
    assert parent["target_coverage"] == 8000 + 50000 + 100000 * 10


def test_no_health_insurance_is_not_full_marks():
    uninsured = ins.calculate_insurance_metrics(90000, has_health_coverage=False)
    unknown = ins.calculate_insurance_metrics(90000)                 # legacy callers: unchanged behaviour
    assert uninsured["health_insurance"]["status"] == "No Health Coverage"
    assert uninsured["coverage_adequacy_pct"] < unknown["coverage_adequacy_pct"]
    assert unknown["health_insurance"]["status"] == "No Policy Limit Specified"


def test_insurance_without_income_is_unscored():
    r = health(annual_gross_income=0)
    assert "insurance" in r["health_summary"]["unscored"]


# ---------------------------------------------------------------------------- investments
H = inv.InvestmentHolding


def test_index_funds_are_not_concentration_risk():
    r = inv.analyze_investments([H("Index", 90, "EQUITIES", is_diversified=True),
                                 H("Bonds", 10, "FIXED_INCOME", is_diversified=True)], 32)
    assert r["concentration_analysis"]["flagged_single_stocks"] == [] and r["concentration_penalty_points"] == 0


def test_single_stock_concentration_now_costs_points():
    spread = inv.analyze_investments([H("Index", 70, "EQUITIES", is_diversified=True),
                                      H("Bonds", 30, "FIXED_INCOME", is_diversified=True)], 40)
    risky = inv.analyze_investments([H("ACME", 70, "EQUITIES"), H("Bonds", 30, "FIXED_INCOME", is_diversified=True)], 40)
    assert risky["concentration_penalty_points"] == 30.0           # (0.70 - 0.10) * 50 = 30, the cap
    s_spread = fh.score_domains({"status": "x"}, {"target_months": 6}, investment_data=spread)[0]["investment"]
    s_risky = fh.score_domains({"status": "x"}, {"target_months": 6}, investment_data=risky)[0]["investment"]
    assert s_spread == 100.0 and s_risky == 70.0                   # identical allocation, 30 points apart


def test_employer_stock_is_concentration_even_if_marked_diversified():
    r = inv.analyze_investments([H("Employer", 40, "EQUITIES", is_employer_stock=True, is_diversified=True),
                                 H("Index", 60, "EQUITIES", is_diversified=True)], 32)
    assert r["concentration_analysis"]["employer_stock_exposure_pct"] == 0.4
    assert len(r["concentration_analysis"]["flagged_single_stocks"]) == 1


def test_empty_portfolio_has_same_keys_as_populated_one():
    empty = inv.analyze_investments([], 32)["concentration_analysis"]
    full = inv.analyze_investments([H("A", 1, "EQUITIES")], 32)["concentration_analysis"]
    assert set(empty) == set(full)


# ----------------------------------------------------------------------------- retirement
def acct(contrib=450, rate=0.5, cap=0.06, balance=42000):
    return ret.RetirementAccount(name="401k", current_balance=balance, monthly_contribution=contrib,
                                 account_type="401K", employer_match_rate=rate, employer_match_cap=cap)


def test_employer_match_gap_is_reported():
    r = ret.analyze_retirement(32, 95000, [acct()], 65)
    m = r["employer_match_analysis"][0]
    # full match needs 6% of $7,916.67 = $475/mo; contributing $450 leaves $25 short, forgoing 50% of it
    assert m["contribution_for_full_match"] == 475.0 and m["extra_contribution_needed"] == 25.0
    assert r["total_monthly_match_forgone"] == 12.5
    assert ret.analyze_retirement(32, 95000, [acct(contrib=600)], 65)["total_extra_contribution_for_full_match"] == 0


def test_past_retirement_age_never_reports_lump_sum_as_monthly():
    r = ret.analyze_retirement(70, 95000, [acct(balance=10000)], 65)
    assert r["monthly_contribution_shortfall"] == 0 and r["required_total_monthly_savings"] == 0
    assert r["portfolio_shortfall"] > 0                  # the real gap is still reported as a total


# ---------------------------------------------------------------- recommendations waterfall
DEMO = dict(annual_gross_income=95000, num_dependents=1, consumer_debt=4200, mortgage_balance=215000,
            debts=[{"name": "Visa", "balance": 4200, "apr": 0.2399, "minimum_payment": 120},
                   {"name": "Mortgage", "balance": 215000, "apr": 0.0425, "minimum_payment": 1450}],
            retirement_accounts=[{"name": "401k", "current_balance": 42000, "monthly_contribution": 450,
                                 "account_type": "401K", "employer_match_rate": 0.5, "employer_match_cap": 0.06}],
            monthly_expenses=4840, essential_monthly_expenses=4330, current_liquid_savings=12500)


def test_surplus_is_never_spent_twice():
    p = plan(**DEMO)
    assert p["monthly_surplus"] == 960 and p["total_allocated"] <= 960
    assert sum(a["target_monthly_allocation"] for a in p["action_plan"]) == pytest.approx(p["total_allocated"], abs=0.01)
    # the old engine suggested $960 to debt AND $960 to the emergency fund
    funded = [a for a in p["action_plan"] if a["target_monthly_allocation"] > 0]
    assert sum(a["target_monthly_allocation"] for a in funded) <= 960.01


def test_waterfall_order_and_amounts():
    p = plan(**DEMO)
    by_title = {a["title"]: a for a in p["action_plan"]}
    match = by_title["Capture Your Full Employer Match"]
    toxic = by_title["Accelerate High-Interest Debt Payoff"]
    emergency = by_title["Build Full Emergency Reserves"]
    retirement = by_title["Close Retirement Contribution Gap"]
    assert match["target_monthly_allocation"] == 25                 # the $25 extra needed for the full match
    assert toxic["monthly_need"] == 350 and toxic["target_monthly_allocation"] == 350   # $4,200 over 12 months
    assert emergency["target_monthly_allocation"] == 960 - 25 - 350  # what's left, less than the $1,123 ideal
    assert emergency["monthly_need"] > emergency["target_monthly_allocation"]
    assert retirement["target_monthly_allocation"] == 0              # surplus exhausted, shown as unfunded
    assert p["unfunded_monthly_needs"] > 0
    order = titles(p)
    assert order.index("Capture Your Full Employer Match") < order.index("Build Full Emergency Reserves") \
        < order.index("Close Retirement Contribution Gap")


def test_retirement_gap_is_net_of_match_catch_up():
    r = health(**DEMO)["domain_analyses"]["retirement"]
    item = {a["title"]: a for a in generate_recommendations(health(**DEMO))["action_plan"]}["Close Retirement Contribution Gap"]
    assert item["monthly_need"] == pytest.approx(r["monthly_contribution_shortfall"] - 25 - 12.5, abs=0.01)


def test_deficit_gets_a_recommendation_and_funds_nothing():
    p = plan(monthly_expenses=6300)                         # $500/mo more than take-home
    assert titles(p)[0] == "Close Your Monthly Cash-Flow Deficit"
    assert p["monthly_surplus"] == -500 and p["total_allocated"] == 0
    assert next(a for a in p["action_plan"] if "Deficit" in a["title"])["monthly_need"] == 500


def test_starter_fund_comes_before_everything_fundable():
    p = plan(current_liquid_savings=500, monthly_expenses=3000, essential_monthly_expenses=3000,
             debts=[{"name": "Visa", "balance": 6000, "apr": 0.22, "minimum_payment": 150}])
    order = titles(p)
    assert order.index("Build Starter Emergency Fund") < order.index("Accelerate High-Interest Debt Payoff")
    assert "Build Full Emergency Reserves" not in order      # sequential: starter first, then the full fund


def test_unpayable_debt_recommendation():
    p = plan(debts=[{"name": "Card", "balance": 20000, "apr": 0.25, "minimum_payment": 50}], consumer_debt=20000)
    assert titles(p)[0] == "Payments Don't Cover Interest"


def test_uninsured_and_concentration_recommendations():
    p = plan(has_health_coverage=False,
             investment_holdings=[{"name": "ACME", "value": 50000, "category": "EQUITIES", "is_employer_stock": True},
                                  {"name": "Bonds", "value": 10000, "category": "FIXED_INCOME", "is_diversified": True}])
    assert "Obtain Health Insurance Coverage" in titles(p) and "Reduce Single-Stock Concentration" in titles(p)


# -------------------------------------------------------------------- property / fuzz tests
def random_profile(rng):
    net = rng.uniform(1500, 15000)
    return {
        "age": rng.randint(20, 80), "net_monthly_income": net, "annual_gross_income": net * 12 * rng.uniform(1.1, 1.5),
        "monthly_expenses": net * rng.uniform(0.3, 1.4), "current_liquid_savings": rng.choice([0, rng.uniform(0, 80000)]),
        "num_dependents": rng.randint(0, 4), "job_stability": rng.choice(["STABLE", "VARIABLE", "FREELANCE"]),
        "target_emergency_months": rng.choice([None, 3, 6, 12]), "risk_tolerance": rng.choice(["CONSERVATIVE", "MODERATE", "AGGRESSIVE"]),
        "has_health_coverage": rng.choice([True, False, None]),
        "debts": [{"name": f"d{i}", "balance": rng.uniform(100, 60000), "apr": rng.uniform(0, 0.3),
                   "minimum_payment": rng.choice([0, rng.uniform(10, 900)])} for i in range(rng.randint(0, 4))],
        "retirement_accounts": [{"name": "r", "current_balance": rng.uniform(0, 400000), "monthly_contribution": rng.uniform(0, 2000),
                                 "account_type": "401K", "employer_match_rate": rng.choice([0, 0.5, 1.0]),
                                 "employer_match_cap": rng.choice([0, 0.03, 0.06])}] if rng.random() < 0.8 else [],
        "investment_holdings": [{"name": f"h{i}", "value": rng.uniform(100, 90000), "category": rng.choice(["EQUITIES", "FIXED_INCOME", "CASH", "OTHER"]),
                                 "is_employer_stock": rng.random() < 0.2, "is_diversified": rng.random() < 0.5} for i in range(rng.randint(0, 5))],
    }


def test_fuzz_invariants_hold_for_hundreds_of_random_profiles():
    rng = random.Random(1234)
    for _ in range(400):
        profile = random_profile(rng)
        report = fh.calculate_financial_health(profile)
        s = report["health_summary"]
        assert all(0.0 <= v <= 100.0 for v in s["sub_scores"].values()), (profile, s)
        assert 0.0 <= s["composite_score"] <= 100.0
        assert set(s["sub_scores"]) | set(s["unscored"]) == set(fh.DEFAULT_CATEGORY_WEIGHTS)
        assert sum(s["weights_used"].values()) == pytest.approx(1.0, abs=0.001)
        p = generate_recommendations(report)
        assert p["total_allocated"] <= max(0.0, p["monthly_surplus"]) + 0.011
        assert p["unallocated_surplus"] >= -0.011
        assert all(a["target_monthly_allocation"] <= a["monthly_need"] + 0.011 for a in p["action_plan"])
        priorities = [a["priority"] for a in p["action_plan"]]
        assert priorities == sorted(priorities)
        json.dumps(json_safe({**report, "plan": p}), allow_nan=False)      # always storable
