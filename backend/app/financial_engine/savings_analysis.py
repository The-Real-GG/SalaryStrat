"""
my notes:

- DEFAULT_TARGET_SAVINGS_RATE / DEFAULT_MIN_SAVINGS_RATE constants: baseline fallback thresholds
- PRETAX_CATEGORIES dict: pre-configured pre-tax deduction types
- PreTaxContribution.amount field: monthly dollar amount
- PreTaxContribution.category field: e.g. 401k hsa fsa pension other
- reverse_engineer_savings_rate function: calculates the exact savings rate required to achieve a target monthly savings dollar goal
- post_tax_surplus / total_monthly_savings logic: cash flow calculations
- target_savings_rate if block: reverse engineer target savings rate
- status classification if block: classifying current savings status
- shortfall calculation: how short are they savings wise
- if __name__ == "__main__": example test case for testing
- target_monthly_savings_goal parameter in main: reverse-engineers target rate
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

DEFAULT_TARGET_SAVINGS_RATE = 0.20
DEFAULT_MIN_SAVINGS_RATE = 0.10

PRETAX_CATEGORIES = {
    "401K": "401(k) / 403(b) Retirement Contribution",
    "HSA": "Health Savings Account",
    "FSA": "Flexible Spending Account",
    "PENSION": "Pre-Tax Pension Contribution",
    "OTHER": "Other Pre-Tax Deduction",
}


@dataclass
class PreTaxContribution:
    name: str
    amount: float
    category: str = "OTHER"


def reverse_engineer_savings_rate(effective_income: float, required_monthly_savings: float) -> float:
    if effective_income <= 0:
        return 0.0
    return round(required_monthly_savings / effective_income, 4)


def calculate_savings_metrics(net_monthly_income: float,
                              monthly_expenses: float,
                              pre_tax_contributions: Optional[List[PreTaxContribution]] = None,
                              custom_target_savings_rate: Optional[float] = None,
                              target_monthly_savings_goal: Optional[float] = None,
                              ) -> Dict[str, Any]:

    if pre_tax_contributions is None:
        pre_tax_contributions = []

    total_pre_tax_savings = sum(item.amount for item in pre_tax_contributions)

    effective_income = net_monthly_income + total_pre_tax_savings

    if effective_income <= 0:
        return {
            "net_income": net_monthly_income,
            "effective_income": 0.0,
            "post_tax_surplus": 0.0,
            "total_monthly_savings": 0.0,
            "effective_savings_rate": 0.0,
            "target_savings_rate": DEFAULT_TARGET_SAVINGS_RATE,
            "status": "No Income",
            "shortfall_to_target": 0.0,
            "pre_tax_breakdown": [],
            "target_source": "Default Baseline",
        }

    post_tax_surplus = net_monthly_income - monthly_expenses
    total_monthly_savings = post_tax_surplus + total_pre_tax_savings
    effective_savings_rate = total_monthly_savings / effective_income

    if target_monthly_savings_goal is not None and target_monthly_savings_goal > 0:
        target_savings_rate = reverse_engineer_savings_rate(effective_income, target_monthly_savings_goal)
        target_source = f"Reverse-Engineered Goal (${target_monthly_savings_goal:,.2f}/mo)"
    elif custom_target_savings_rate is not None:
        target_savings_rate = custom_target_savings_rate
        target_source = "Custom User Setting"
    else:
        target_savings_rate = DEFAULT_TARGET_SAVINGS_RATE
        target_source = "Default Baseline (20%)"

    if effective_savings_rate >= target_savings_rate:
        status = "On Track" if target_monthly_savings_goal else "Strong"
    elif effective_savings_rate >= DEFAULT_MIN_SAVINGS_RATE:
        status = "Moderate"
    elif effective_savings_rate > 0:
        status = "Low"
    else:
        status = "Deficit"

    target_required_savings = effective_income * target_savings_rate
    shortfall = max(0.0, target_required_savings - total_monthly_savings)

    pre_tax_summary = [
        {
            "name": item.name,
            "amount": item.amount,
            "category": item.category,
            "description": PRETAX_CATEGORIES.get(item.category, "Other Pre-Tax"),
        }
        for item in pre_tax_contributions
    ]

    return {
        "net_monthly_income": round(net_monthly_income, 2),
        "effective_income": round(effective_income, 2),
        "monthly_expenses": round(monthly_expenses, 2),
        "post_tax_surplus": round(post_tax_surplus, 2),
        "total_pre_tax_savings": round(total_pre_tax_savings, 2),
        "total_monthly_savings": round(total_monthly_savings, 2),
        "effective_savings_rate": round(effective_savings_rate, 4),
        "target_savings_rate": round(target_savings_rate, 4),
        "target_source": target_source,
        "status": status,
        "shortfall_to_target": round(shortfall, 2),
        "pre_tax_breakdown": pre_tax_summary,
    }


if __name__ == "__main__":
    sample_pretax = [
        PreTaxContribution(name="Company 401k", amount=400.0, category="401K"),
        PreTaxContribution(name="Health Savings Account", amount=100.0, category="HSA"),
    ]

    results = calculate_savings_metrics(
        net_monthly_income=4500.0,
        monthly_expenses=3200.0,
        target_monthly_savings_goal=1500.0,
    )

    print("--- Flexible Savings Engine Analysis ---")
    for key, val in results.items():
        print(f"{key}: {val}")