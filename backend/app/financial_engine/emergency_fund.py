from typing import Dict, Any, Optional

# the default fallback targets in months
DEFAULT_MIN_TARGET_MONTHS = 3.0
DEFAULT_STANDARD_TARGET_MONTHS = 6.0
DEFAULT_MAX_TARGET_MONTHS = 12.0

# Calculates emergency fund adequacy, shortfall, timeline to target, and cash drag risk.
def calculate_emergency_fund_metrics(current_liquid_savings: float,
                                     monthly_expenses: float,
                                     essential_monthly_expenses: Optional[float] = None,
                                     target_months: float = DEFAULT_STANDARD_TARGET_MONTHS,
                                     monthly_allocated_savings: float = 0.0,
                                     job_stability: str = "STABLE",   # 'STABLE', 'VARIABLE', 'FREELANCE'
                                     ) -> Dict[str, Any]:
    # Use essential expenses if provided otherwise fallback to general expenses
    base_expense = essential_monthly_expenses if essential_monthly_expenses and essential_monthly_expenses > 0 else monthly_expenses

    if base_expense <= 0:
        return {
            "current_months_covered": 0.0,
            "target_months": target_months,
            "target_amount": 0.0,
            "shortfall": 0.0,
            "status": "No Expense Data",
            "months_to_reach_target": 0.0,
            "cash_drag_amount": 0.0,
        }

    # 1. Adjust recommended target months based on job stability if user didn't override
    if target_months == DEFAULT_STANDARD_TARGET_MONTHS:
        if job_stability.upper() == "VARIABLE":
            target_months = 6.0
        elif job_stability.upper() == "FREELANCE":
            target_months = 9.0

    # 2. Runway calculations
    current_months = current_liquid_savings / base_expense
    target_amount = base_expense * target_months
    shortfall = max(0.0, target_amount - current_liquid_savings)

    # 3. Cash drag (excess cash over 12 months of expenses)
    max_recommended_amount = base_expense * DEFAULT_MAX_TARGET_MONTHS
    cash_drag_amount = max(0.0, current_liquid_savings - max_recommended_amount)

    # 4. Status determination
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

    # 5. Estimated months to reach target
    if shortfall == 0.0:
        months_to_target = 0.0
    elif monthly_allocated_savings > 0:
        months_to_target = round(shortfall / monthly_allocated_savings, 1)
    else:
        months_to_target = float("inf")  # Cannot reach target without allocated savings

    return {
        "current_liquid_savings": round(current_liquid_savings, 2),
        "base_monthly_expense": round(base_expense, 2),
        "current_months_covered": round(current_months, 2),
        "target_months": target_months,
        "target_amount": round(target_amount, 2),
        "shortfall": round(shortfall, 2),
        "status": status,
        "monthly_allocated_savings": round(monthly_allocated_savings, 2),
        "months_to_reach_target": months_to_target,
        "cash_drag_amount": round(cash_drag_amount, 2),
    }


if __name__ == "__main__":
    # example tc
    res = calculate_emergency_fund_metrics(
        current_liquid_savings=7000.0,
        monthly_expenses=3500.0,
        essential_monthly_expenses=2800.0,
        monthly_allocated_savings=500.0,
        job_stability="STABLE",
    )

    print("--- Emergency Fund Engine Analysis ---")
    for k, v in res.items():
        print(f"{k}: {v}")