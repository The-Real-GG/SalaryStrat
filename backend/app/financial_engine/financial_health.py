"""
my notes:

- DEFAULT_CATEGORY_WEIGHTS constant: weight distribution for computing composite health score (Emergency, Debt, Savings, Retirement, Insurance, Investment)
- HealthScoreBreakdown dataclass: schema holding individual 0-100 domain sub-scores and aggregate metrics
- calculate_domain_sub_scores function: converts raw sub-engine metrics into 0-100 normalized scores using baseline benchmarks
- calculate_composite_score function: applies weighted average formula to domain sub-scores to produce overall score
- identify_primary_bottleneck function: scans sub-scores to pinpoint the single weakest financial area requiring focus
- get_health_grade function: maps 0-100 composite score to readable health tiers (Excellent, Good, Fair, At Risk)
- calculate_financial_health function: master orchestrator executing sub-engine analyses and compiling the master output payload
- if __name__ == "__main__": local test case verifying multi-domain aggregation, scoring, and bottleneck identification
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List

try:
    from app.financial_engine.savings_analysis import calculate_savings_metrics
    from app.financial_engine.emergency_fund import calculate_emergency_fund_metrics
except ImportError:
    pass

DEFAULT_CATEGORY_WEIGHTS = {
    "emergency": 0.25,
    "debt": 0.25,
    "savings": 0.20,
    "retirement": 0.15,
    "insurance": 0.10,
    "investment": 0.05,
}


@dataclass
class HealthScoreBreakdown:
    composite_score: float
    grade: str
    primary_bottleneck: str
    sub_scores: Dict[str, float]


def calculate_domain_sub_scores(
        savings_data: Dict[str, Any],
        emergency_data: Dict[str, Any],
        debt_data: Optional[Dict[str, Any]] = None,
        retirement_data: Optional[Dict[str, Any]] = None,
        insurance_data: Optional[Dict[str, Any]] = None,
        investment_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, float]:
    sub_scores = {}

    target_months = emergency_data.get("target_months", 6.0)
    current_months = emergency_data.get("current_months_covered", 0.0)
    if target_months > 0:
        sub_scores["emergency"] = min(100.0, round((current_months / target_months) * 100.0, 1))
    else:
        sub_scores["emergency"] = 0.0

    effective_rate = savings_data.get("effective_savings_rate", 0.0)
    target_rate = savings_data.get("target_savings_rate", 0.20)
    if target_rate > 0:
        sub_scores["savings"] = min(100.0, round((effective_rate / target_rate) * 100.0, 1))
    else:
        sub_scores["savings"] = 0.0

    if debt_data:
        dti = debt_data.get("dti_ratio", 0.0)
        has_toxic_debt = debt_data.get("has_high_interest_debt", False)
        base_debt_score = max(0.0, 100.0 - (dti * 200.0))
        if has_toxic_debt:
            base_debt_score = max(0.0, base_debt_score - 30.0)
        sub_scores["debt"] = round(base_debt_score, 1)
    else:
        sub_scores["debt"] = 100.0

    if retirement_data:
        projected = retirement_data.get("projected_nest_egg", 0.0)
        required = retirement_data.get("target_nest_egg", 1.0)
        sub_scores["retirement"] = min(100.0, round((projected / required) * 100.0, 1)) if required > 0 else 0.0
    else:
        sub_scores["retirement"] = 50.0

    if insurance_data:
        coverage_pct = insurance_data.get("coverage_adequacy_pct", 0.0)
        sub_scores["insurance"] = min(100.0, round(coverage_pct * 100.0, 1))
    else:
        sub_scores["insurance"] = 50.0

    if investment_data:
        alignment = investment_data.get("target_alignment_pct", 1.0)
        sub_scores["investment"] = round(alignment * 100.0, 1)
    else:
        sub_scores["investment"] = 50.0

    return sub_scores


def calculate_composite_score(
        sub_scores: Dict[str, float],
        weights: Dict[str, float] = DEFAULT_CATEGORY_WEIGHTS
) -> float:
    total_score = sum(sub_scores[category] * weights.get(category, 0.0) for category in sub_scores)
    return round(total_score, 1)


def get_health_grade(composite_score: float) -> str:
    if composite_score >= 90.0:
        return "Excellent"
    elif composite_score >= 75.0:
        return "Good"
    elif composite_score >= 60.0:
        return "Fair"
    else:
        return "At Risk"


def identify_primary_bottleneck(sub_scores: Dict[str, float]) -> str:
    if not sub_scores:
        return "None"

    lowest_category = min(sub_scores, key=sub_scores.get)
    category_names = {
        "emergency": "Emergency Reserve",
        "debt": "Debt Service & Leverage",
        "savings": "Savings Rate Flow",
        "retirement": "Retirement Progress",
        "insurance": "Insurance Protection",
        "investment": "Investment Allocation",
    }
    return category_names.get(lowest_category, lowest_category.title())


def calculate_financial_health(
        profile_data: Dict[str, Any],
        custom_weights: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    weights = custom_weights if custom_weights else DEFAULT_CATEGORY_WEIGHTS

    savings_results = calculate_savings_metrics(
        net_monthly_income=profile_data.get("net_monthly_income", 0.0),
        monthly_expenses=profile_data.get("monthly_expenses", 0.0),
        pre_tax_contributions=profile_data.get("pre_tax_contributions", []),
        custom_target_savings_rate=profile_data.get("custom_target_savings_rate"),
        target_monthly_savings_goal=profile_data.get("target_monthly_savings_goal"),
    )

    emergency_results = calculate_emergency_fund_metrics(
        current_liquid_savings=profile_data.get("current_liquid_savings", 0.0),
        monthly_expenses=profile_data.get("monthly_expenses", 0.0),
        essential_monthly_expenses=profile_data.get("essential_monthly_expenses"),
        target_months=profile_data.get("target_emergency_months", 6.0),
        monthly_allocated_savings=savings_results["post_tax_surplus"],
        job_stability=profile_data.get("job_stability", "STABLE"),
    )

    debt_results = profile_data.get("debt_analysis_results")
    retirement_results = profile_data.get("retirement_analysis_results")
    insurance_results = profile_data.get("insurance_analysis_results")
    investment_results = profile_data.get("investment_analysis_results")

    sub_scores = calculate_domain_sub_scores(
        savings_data=savings_results,
        emergency_data=emergency_results,
        debt_data=debt_results,
        retirement_data=retirement_results,
        insurance_data=insurance_results,
        investment_data=investment_results,
    )

    composite = calculate_composite_score(sub_scores, weights)
    grade = get_health_grade(composite)
    bottleneck = identify_primary_bottleneck(sub_scores)

    return {
        "health_summary": {
            "composite_score": composite,
            "grade": grade,
            "primary_bottleneck": bottleneck,
            "sub_scores": sub_scores,
        },
        "domain_analyses": {
            "savings": savings_results,
            "emergency_fund": emergency_results,
            "debt": debt_results,
            "retirement": retirement_results,
            "insurance": insurance_results,
            "investment": investment_results,
        },
    }


if __name__ == "__main__":
    sample_user_profile = {
        "net_monthly_income": 5000.0,
        "monthly_expenses": 3500.0,
        "current_liquid_savings": 7000.0,
        "job_stability": "STABLE",
        "debt_analysis_results": {
            "dti_ratio": 0.10,
            "has_high_interest_debt": False,
        },
        "retirement_analysis_results": {
            "projected_nest_egg": 400000.0,
            "target_nest_egg": 1000000.0,
        },
    }

    report = calculate_financial_health(sample_user_profile)

    print("--- Master Financial Health Report ---")
    print(f"Composite Score: {report['health_summary']['composite_score']} / 100")
    print(f"Grade: {report['health_summary']['grade']}")
    print(f"Primary Bottleneck: {report['health_summary']['primary_bottleneck']}")
    print("\nDomain Sub-Scores:")
    for domain, score in report["health_summary"]["sub_scores"].items():
        print(f"  - {domain.title()}: {score}")