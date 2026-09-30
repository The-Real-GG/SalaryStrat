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
    from app.financial_engine.savings_analysis import calculate_savings_metrics, PreTaxContribution
    from app.financial_engine.emergency_fund import calculate_emergency_fund_metrics
    from app.financial_engine.retirement_analysis import analyze_retirement, RetirementAccount
    from app.financial_engine.insurance_analysis import calculate_insurance_metrics
    from app.financial_engine.investment_analysis import analyze_investments, InvestmentHolding
    from app.financial_engine.debt_analysis import analyze_debt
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



def _parse_pre_tax_contributions(raw_items: Optional[List[Any]]) -> List[PreTaxContribution]:
    if not raw_items:
        return []
    return [
        item if isinstance(item, PreTaxContribution) else PreTaxContribution(**item)
        for item in raw_items
    ]


def _parse_retirement_accounts(raw_items: Optional[List[Any]]) -> List[RetirementAccount]:
    if not raw_items:
        return []
    return [
        item if isinstance(item, RetirementAccount) else RetirementAccount(**item)
        for item in raw_items
    ]


def _parse_investment_holdings(raw_items: Optional[List[Any]]) -> List[InvestmentHolding]:
    if not raw_items:
        return []
    return [
        item if isinstance(item, InvestmentHolding) else InvestmentHolding(**item)
        for item in raw_items
    ]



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
        projected = retirement_data.get("total_projected_nest_egg", 0.0)
        required = retirement_data.get("target_nest_egg", 1.0)
        sub_scores["retirement"] = min(100.0, round((projected / required) * 100.0, 1)) if required > 0 else 0.0
    else:
        sub_scores["retirement"] = 50.0

    if insurance_data:
        if "coverage_adequacy_pct" in insurance_data:
            coverage_pct = insurance_data.get("coverage_adequacy_pct", 0.0)
        else:
            life_ok = 1.0 if insurance_data.get("life_insurance", {}).get("shortfall", 0.0) == 0 else 0.5
            disability_ok = 1.0 if insurance_data.get("disability_insurance", {}).get("shortfall", 0.0) == 0 else 0.5
            health_ok = 1.0 if insurance_data.get("health_insurance", {}).get("shortfall", 0.0) == 0 else 0.5
            coverage_pct = (life_ok + disability_ok + health_ok) / 3.0
        sub_scores["insurance"] = min(100.0, round(coverage_pct * 100.0, 1))
    else:
        sub_scores["insurance"] = 50.0

    if investment_data:
        if "target_alignment_pct" in investment_data:
            alignment = investment_data.get("target_alignment_pct", 1.0)
        else:
            drifts = investment_data.get("allocation_drift", {}).values()
            total_drift = sum(abs(d) for d in drifts) if drifts else 0.0
            alignment = max(0.0, 1.0 - (total_drift / 2.0))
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

    pre_tax_contributions = [
        PreTaxContribution(**item) if isinstance(item, dict) else item
        for item in profile_data.get("pre_tax_contributions", [])
    ]
    retirement_accounts = [
        RetirementAccount(**item) if isinstance(item, dict) else item
        for item in profile_data.get("retirement_accounts", [])
    ]
    investment_holdings = [
        InvestmentHolding(**item) if isinstance(item, dict) else item
        for item in profile_data.get("investment_holdings", [])
    ]

    savings_results = calculate_savings_metrics(
        net_monthly_income=profile_data.get("net_monthly_income", 0.0),
        monthly_expenses=profile_data.get("monthly_expenses", 0.0),
        pre_tax_contributions=pre_tax_contributions,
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

    if "debt_analysis_results" in profile_data:
        debt_results = profile_data["debt_analysis_results"]
    elif "analyze_debt" in globals():
        debt_results = analyze_debt(
            gross_annual_income=profile_data.get("annual_gross_income", profile_data.get("net_monthly_income", 0.0) * 12),
            debts=profile_data.get("debts", [])
        )
    else:
        debt_results = None

    retirement_results = analyze_retirement(
        current_age=profile_data.get("age", 30),
        annual_gross_income=profile_data.get("annual_gross_income", 0.0),
        accounts=retirement_accounts,
        target_retirement_age=profile_data.get("target_retirement_age", 67),
        desired_annual_retirement_expenses=profile_data.get("desired_annual_retirement_expenses"),
    )

    insurance_results = calculate_insurance_metrics(
        gross_annual_income=profile_data.get("annual_gross_income", 0.0),
        num_dependents=profile_data.get("num_dependents", 0),
        consumer_debt=profile_data.get("consumer_debt", 0.0),
        mortgage_balance=profile_data.get("mortgage_balance", 0.0),
        education_fund_goal=profile_data.get("education_fund_goal", 0.0),
        existing_life_coverage=profile_data.get("existing_life_coverage", 0.0),
        existing_monthly_disability_benefit=profile_data.get("existing_monthly_disability_benefit", 0.0),
        health_max_out_of_pocket=profile_data.get("health_max_out_of_pocket", 0.0),
        liquid_health_reserves=profile_data.get("liquid_health_reserves", 0.0),
    )

    investment_results = analyze_investments(
        holdings=investment_holdings,
        age=profile_data.get("age", 30),
        risk_tolerance=profile_data.get("risk_tolerance", "MODERATE"),
    )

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