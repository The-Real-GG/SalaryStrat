"""
notes:

- DEFAULT_MIN_TARGET_MONTHS / DEFAULT_STANDARD_TARGET_MONTHS / DEFAULT_MAX_TARGET_MONTHS constant variables: default fallback targets in months
- calculate_emergency_fund_metrics function: calculates emergency fund adequacy shortfall timeline to target and cash drag risk
- job_stability parameter: accepted options are stable variable freelance
- base_expense assignment: use essential expenses if provided otherwise fallback to general expenses
- job stability adjust check: adjust recommended target months based on job stability if user didnt override
- current_months / target_amount / shortfall logic: runway calculations
- max_recommended_amount / cash_drag_amount logic: cash drag excess cash over 12 months of expenses
- status check if block: status determination
- months_to_target calculation: estimated months to reach target
- months_to_target = float("inf"): cannot reach target without allocated savings
- if __name__ == "__main__": example test case
"""

from typing import Dict, Any, Optional

DEFAULT_MIN_TARGET_MONTHS = 3.0
DEFAULT_STANDARD_TARGET_MONTHS = 6.0
DEFAULT_MAX_TARGET_MONTHS = 12.0

# Recommended reserve by income stability (used whenever the user has not chosen their own target).
RECOMMENDED_MONTHS_BY_STABILITY = {
    "STABLE": 6.0,
    "VARIABLE": 7.5,     # commission / seasonal / contract income: between stable and freelance
    "FREELANCE": 9.0,
}


def calculate_emergency_fund_metrics(current_liquid_savings: float,
                                     monthly_expenses: float,
                                     essential_monthly_expenses: Optional[float] = None,
                                     target_months: Optional[float] = None,
                                     monthly_allocated_savings: float = 0.0,
                                     job_stability: str = "STABLE",
                                     ) -> Dict[str, Any]:
    base_expense = essential_monthly_expenses if essential_monthly_expenses and essential_monthly_expenses > 0 else monthly_expenses

    # target_months=None means "automatic": use the recommendation for this income stability.
    # An explicit value is always respected as the user's own choice (no hidden overrides).
    recommended_months = RECOMMENDED_MONTHS_BY_STABILITY.get((job_stability or "STABLE").upper(),
                                                             DEFAULT_STANDARD_TARGET_MONTHS)
    if target_months is None:
        target_months = recommended_months
        target_source = "Recommended for your income stability"
    else:
        target_source = "Your own target"

    if base_expense <= 0:
        return {
            "current_months_covered": 0.0,
            "target_months": target_months,
            "recommended_months": recommended_months,
            "target_source": target_source,
            "target_below_recommended": target_months < recommended_months,
            "target_amount": 0.0,
            "shortfall": 0.0,
            "status": "No Expense Data",
            "months_to_reach_target": 0.0,
            "cash_drag_amount": 0.0,
        }

    current_months = current_liquid_savings / base_expense
    target_amount = base_expense * target_months
    shortfall = max(0.0, target_amount - current_liquid_savings)

    max_recommended_amount = base_expense * DEFAULT_MAX_TARGET_MONTHS
    cash_drag_amount = max(0.0, current_liquid_savings - max_recommended_amount)

    if current_months >= DEFAULT_MAX_TARGET_MONTHS:
        status = "Overfunded (Cash Drag Risk)"
    elif current_months >= target_months:
        status = "Healthy"
    elif current_months >= DEFAULT_MIN_TARGET_MONTHS:
        status = "Adequate"
    elif current_months > 0:
        status = "Needs Improvement"
    else:
        status = "Critical (No Reserves)"

    if shortfall == 0.0:
        months_to_target = 0.0
    elif monthly_allocated_savings > 0:
        months_to_target = round(shortfall / monthly_allocated_savings, 1)
    else:
        months_to_target = float("inf")

    return {
        "current_liquid_savings": round(current_liquid_savings, 2),
        "base_monthly_expense": round(base_expense, 2),
        "current_months_covered": round(current_months, 2),
        "target_months": target_months,
        "recommended_months": recommended_months,
        "target_source": target_source,
        "target_below_recommended": target_months < recommended_months,
        "target_amount": round(target_amount, 2),
        "shortfall": round(shortfall, 2),
        "status": status,
        "monthly_allocated_savings": round(monthly_allocated_savings, 2),
        "months_to_reach_target": months_to_target,
        "cash_drag_amount": round(cash_drag_amount, 2),
    }
