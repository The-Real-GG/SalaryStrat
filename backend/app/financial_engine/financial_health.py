from dataclasses import dataclass
from typing import Dict, Any, Optional, List, Tuple

from backend.app.financial_engine.savings_analysis import calculate_savings_metrics, PreTaxContribution
from backend.app.financial_engine.emergency_fund import calculate_emergency_fund_metrics
from backend.app.financial_engine.retirement_analysis import analyze_retirement, RetirementAccount
from backend.app.financial_engine.insurance_analysis import calculate_insurance_metrics
from backend.app.financial_engine.investment_analysis import analyze_investments, InvestmentHolding
from backend.app.financial_engine.debt_analysis import analyze_debts, DebtItem

DEFAULT_CATEGORY_WEIGHTS = {
    "emergency": 0.25,
    "debt": 0.25,
    "savings": 0.20,
    "retirement": 0.15,
    "insurance": 0.10,
    "investment": 0.05,
}

# Debt score: 100 while debt payments are <= 10% of gross income, falling in a straight line to 0 at 50%.
# (Lines up with the engine's own bands: <=20% Low Risk, <=36% Moderate, above that High Risk.)
DTI_FULL_SCORE_CEILING = 0.10
DTI_ZERO_SCORE_FLOOR = 0.50
# Toxic (high-APR) debt penalty scales with its size relative to annual income: a $200 card balance
# is a flag (5 points); balances >= 10% of annual income take the full 30.
TOXIC_PENALTY_MIN = 5.0
TOXIC_PENALTY_MAX = 30.0
TOXIC_FULL_PENALTY_PCT_OF_INCOME = 0.10

CATEGORY_NAMES = {
    "emergency": "Emergency Reserve",
    "debt": "Debt Service & Leverage",
    "savings": "Savings Rate Flow",
    "retirement": "Retirement Progress",
    "insurance": "Insurance Protection",
    "investment": "Investment Allocation",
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
    parsed = []
    for item in raw_items:
        if isinstance(item, PreTaxContribution):
            parsed.append(item)
        elif isinstance(item, dict):
            d = item.copy()
            if "monthly_amount" in d and "amount" not in d:
                d["amount"] = d.pop("monthly_amount")
            if "title" in d and "name" not in d:
                d["name"] = d.pop("title")
            parsed.append(PreTaxContribution(**d))
    return parsed


def _parse_retirement_accounts(raw_items: Optional[List[Any]]) -> List[RetirementAccount]:
    if not raw_items:
        return []
    parsed = []
    for item in raw_items:
        if isinstance(item, RetirementAccount):
            parsed.append(item)
        elif isinstance(item, dict):
            d = item.copy()
            if "account_name" in d and "name" not in d:
                d["name"] = d.pop("account_name")
            if "employer_match_pct" in d and "employer_match_rate" not in d:
                d["employer_match_rate"] = d.pop("employer_match_pct")
            if "employer_match_cap_pct" in d and "employer_match_cap" not in d:
                d["employer_match_cap"] = d.pop("employer_match_cap_pct")
            if "balance" in d and "current_balance" not in d:
                d["current_balance"] = d.pop("balance")
            parsed.append(RetirementAccount(**d))
    return parsed


def _parse_investment_holdings(raw_items: Optional[List[Any]]) -> List[InvestmentHolding]:
    if not raw_items:
        return []
    parsed = []
    for item in raw_items:
        if isinstance(item, InvestmentHolding):
            parsed.append(item)
        elif isinstance(item, dict):
            d = item.copy()
            if "holding_name" in d and "name" not in d:
                d["name"] = d.pop("holding_name")
            parsed.append(InvestmentHolding(**d))
    return parsed


def _parse_debts(raw_items: Optional[List[Any]]) -> List[DebtItem]:
    if not raw_items:
        return []
    parsed = []
    for item in raw_items:
        if isinstance(item, DebtItem):
            parsed.append(item)
        elif isinstance(item, dict):
            parsed.append(DebtItem(
                name=item.get("name", "Debt"),
                balance=item.get("balance", 0.0),
                apr=item.get("apr", 0.0),
                minimum_payment=item.get("minimum_payment", 0.0),
            ))
    return parsed


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


def score_debt(debt_data: Dict[str, Any]) -> float:
    """DTI component minus a toxic/unpayable-debt penalty, kept within 0-100."""
    dti = debt_data.get("dti_ratio", 0.0)
    span = DTI_ZERO_SCORE_FLOOR - DTI_FULL_SCORE_CEILING
    base = 100.0 - max(0.0, dti - DTI_FULL_SCORE_CEILING) / span * 100.0

    penalty = 0.0
    if debt_data.get("has_unpayable_debt"):
        penalty = TOXIC_PENALTY_MAX            # a payment that doesn't cover interest is the worst case
    elif debt_data.get("has_high_interest_debt"):
        pct = debt_data.get("toxic_balance_pct_of_income")
        if pct is None:
            penalty = TOXIC_PENALTY_MAX
        else:
            penalty = max(TOXIC_PENALTY_MIN,
                          min(TOXIC_PENALTY_MAX, pct / TOXIC_FULL_PENALTY_PCT_OF_INCOME * TOXIC_PENALTY_MAX))
    return round(_clamp(base - penalty), 1)


def score_domains(
    savings_data: Dict[str, Any],
    emergency_data: Dict[str, Any],
    debt_data: Optional[Dict[str, Any]] = None,
    retirement_data: Optional[Dict[str, Any]] = None,
    insurance_data: Optional[Dict[str, Any]] = None,
    investment_data: Optional[Dict[str, Any]] = None,
) -> Tuple[Dict[str, float], Dict[str, str]]:
    """
    Returns (scores, unscored). Every score is within 0-100. A category with no usable data is
    reported in `unscored` (with the reason) instead of being scored as 0 or a made-up 50, and
    the composite is computed over the scored categories only.
    """
    scores: Dict[str, float] = {}
    unscored: Dict[str, str] = {}

    target_months = emergency_data.get("target_months", 6.0)
    if emergency_data.get("status") == "No Expense Data":
        unscored["emergency"] = "No expense data"
    elif target_months and target_months > 0:
        current_months = emergency_data.get("current_months_covered", 0.0)
        scores["emergency"] = round(_clamp(current_months / target_months * 100.0), 1)
    else:
        scores["emergency"] = 100.0           # a target of zero months is trivially met

    if savings_data.get("status") == "No Income":
        unscored["savings"] = "No income data"
    else:
        target_rate = savings_data.get("target_savings_rate", 0.20)
        effective_rate = savings_data.get("effective_savings_rate", 0.0)
        # a negative savings rate (spending more than you earn) scores 0, never below
        scores["savings"] = round(_clamp(effective_rate / target_rate * 100.0), 1) if target_rate > 0 else 100.0

    scores["debt"] = score_debt(debt_data) if debt_data else 100.0

    if not retirement_data:
        unscored["retirement"] = "No retirement data"
    else:
        required = retirement_data.get("target_nest_egg", 0.0)
        if required > 0:
            projected = retirement_data.get("total_projected_nest_egg", 0.0)
            scores["retirement"] = round(_clamp(projected / required * 100.0), 1)
        else:
            unscored["retirement"] = "No retirement target (needs income or desired expenses)"

    coverage_pct = None
    if insurance_data:
        if "coverage_adequacy_pct" in insurance_data:
            coverage_pct = insurance_data["coverage_adequacy_pct"]
        else:
            life_ok = 1.0 if insurance_data.get("life_insurance", {}).get("shortfall", 0.0) == 0 else 0.5
            disability_ok = 1.0 if insurance_data.get("disability_insurance", {}).get("shortfall", 0.0) == 0 else 0.5
            health_ok = 1.0 if insurance_data.get("health_insurance", {}).get("shortfall", 0.0) == 0 else 0.5
            coverage_pct = (life_ok + disability_ok + health_ok) / 3.0
    if coverage_pct is None:
        unscored["insurance"] = "No income data to size coverage"
    else:
        scores["insurance"] = round(_clamp(coverage_pct * 100.0), 1)

    if not investment_data or investment_data.get("status") == "No Investment Data":
        unscored["investment"] = "No investment holdings to analyse"
    else:
        if "target_alignment_pct" in investment_data:
            alignment = investment_data["target_alignment_pct"]
        else:
            drifts = investment_data.get("allocation_drift", {}).values()
            alignment = max(0.0, 1.0 - (sum(abs(d) for d in drifts) / 2.0)) if drifts else 1.0
        penalty = investment_data.get("concentration_penalty_points", 0.0)
        scores["investment"] = round(_clamp(alignment * 100.0 - penalty), 1)

    return scores, unscored


def calculate_domain_sub_scores(*args, **kwargs) -> Dict[str, float]:
    """Backward-compatible wrapper: just the scores (categories without data are omitted)."""
    return score_domains(*args, **kwargs)[0]


def normalize_weights(categories, weights: Dict[str, float]) -> Dict[str, float]:
    """Weights restricted to `categories`, rescaled to sum to 1 (equal weights if none are positive)."""
    categories = list(categories)
    raw = {c: max(0.0, weights.get(c, 0.0)) for c in categories}
    total = sum(raw.values())
    if total <= 0:
        return {c: 1.0 / len(categories) for c in categories} if categories else {}
    return {c: raw[c] / total for c in categories}


def calculate_composite_score(
    sub_scores: Dict[str, float],
    weights: Dict[str, float] = DEFAULT_CATEGORY_WEIGHTS
) -> float:
    """Weighted average over the scored categories (weights are re-normalised, so they need not sum to 1)."""
    if not sub_scores:
        return 0.0
    w = normalize_weights(sub_scores, weights)
    return round(sum(sub_scores[c] * w[c] for c in sub_scores), 1)


def get_health_grade(composite_score: float) -> str:
    if composite_score >= 90.0:
        return "Excellent"
    elif composite_score >= 75.0:
        return "Good"
    elif composite_score >= 60.0:
        return "Fair"
    else:
        return "At Risk"


def calculate_points_lost(
    sub_scores: Dict[str, float],
    weights: Dict[str, float] = DEFAULT_CATEGORY_WEIGHTS,
) -> Dict[str, float]:
    """Composite points each category costs you: weight x (100 - score)."""
    if not sub_scores:
        return {}
    w = normalize_weights(sub_scores, weights)
    return {c: round(w[c] * (100.0 - sub_scores[c]), 1) for c in sub_scores}


def identify_primary_bottleneck(
    sub_scores: Dict[str, float],
    weights: Optional[Dict[str, float]] = None,
) -> str:
    """
    The category costing the most composite points. (A low score in a heavily weighted area matters
    more than a lower score in a minor one.) 'None' when nothing is costing points.
    """
    if not sub_scores:
        return "None"
    lost = calculate_points_lost(sub_scores, weights or DEFAULT_CATEGORY_WEIGHTS)
    worst = max(lost, key=lost.get)
    if lost[worst] <= 0:
        return "None"
    return CATEGORY_NAMES.get(worst, worst.title())


def calculate_financial_health(
    profile_data: Dict[str, Any],
    custom_weights: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    weights = custom_weights if custom_weights else DEFAULT_CATEGORY_WEIGHTS

    pre_tax_contributions = _parse_pre_tax_contributions(profile_data.get("pre_tax_contributions", []))
    retirement_accounts = _parse_retirement_accounts(profile_data.get("retirement_accounts", []))
    investment_holdings = _parse_investment_holdings(profile_data.get("investment_holdings", []))

    annual_gross = profile_data.get("annual_gross_income", 0.0)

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
        target_months=profile_data.get("target_emergency_months"),      # None = automatic
        monthly_allocated_savings=savings_results["post_tax_surplus"],
        job_stability=profile_data.get("job_stability", "STABLE"),
    )

    if "debt_analysis_results" in profile_data:
        debt_results = profile_data["debt_analysis_results"]
    else:
        debt_results = analyze_debts(
            debts=_parse_debts(profile_data.get("debts", [])),
            net_monthly_income=profile_data.get("net_monthly_income", 0.0),
            gross_monthly_income=annual_gross / 12.0 if annual_gross > 0 else None,
        )

    retirement_results = analyze_retirement(
        current_age=profile_data.get("age", 30),
        annual_gross_income=annual_gross,
        accounts=retirement_accounts,
        target_retirement_age=profile_data.get("target_retirement_age", 67),
        desired_annual_retirement_expenses=profile_data.get("desired_annual_retirement_expenses"),
    )

    insurance_results = calculate_insurance_metrics(
        gross_annual_income=annual_gross,
        num_dependents=profile_data.get("num_dependents", 0),
        consumer_debt=profile_data.get("consumer_debt", 0.0),
        mortgage_balance=profile_data.get("mortgage_balance", 0.0),
        education_fund_goal=profile_data.get("education_fund_goal", 0.0),
        existing_life_coverage=profile_data.get("existing_life_coverage", 0.0),
        existing_monthly_disability_benefit=profile_data.get("existing_monthly_disability_benefit", 0.0),
        health_max_out_of_pocket=profile_data.get("health_max_out_of_pocket", 0.0),
        liquid_health_reserves=profile_data.get("liquid_health_reserves", 0.0),
        has_health_coverage=profile_data.get("has_health_coverage"),
    )

    investment_results = analyze_investments(
        holdings=investment_holdings,
        age=profile_data.get("age", 30),
        risk_tolerance=profile_data.get("risk_tolerance", "MODERATE"),
    )

    sub_scores, unscored = score_domains(
        savings_data=savings_results,
        emergency_data=emergency_results,
        debt_data=debt_results,
        retirement_data=retirement_results,
        insurance_data=insurance_results,
        investment_data=investment_results,
    )

    composite = calculate_composite_score(sub_scores, weights)
    grade = get_health_grade(composite)
    bottleneck = identify_primary_bottleneck(sub_scores, weights)

    return {
        "health_summary": {
            "composite_score": composite,
            "grade": grade,
            "primary_bottleneck": bottleneck,
            "sub_scores": sub_scores,
            "unscored": unscored,
            "points_lost": calculate_points_lost(sub_scores, weights),
            "weights_used": {c: round(w, 4) for c, w in normalize_weights(sub_scores, weights).items()},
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
