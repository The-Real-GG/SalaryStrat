"""
my notes:

- DEFAULT_INFLATION_RATE constant: standard benchmark inflation rate (2.5%) for real-return adjustments
- DEFAULT_NOMINAL_RETURN constant: expected average nominal annual market growth rate (7.0%)
- DEFAULT_SAFE_WITHDRAWAL_RATE constant: 4% rule benchmark for calculating target portfolio size
- DEFAULT_RETIREMENT_AGE constant: standard target retirement age threshold (67)
- RetirementAccount dataclass: schema for user retirement holdings and monthly contribution parameters
- calculate_real_rate_of_return function: adjusts nominal market returns for inflation using the Fisher equation
- calculate_future_value_lump_sum function: calculates compounded growth of existing account balances
- calculate_future_value_annuity function: computes compound growth of recurring monthly contributions
- calculate_required_monthly_savings function: reverse-engineers the monthly deposit needed to close portfolio shortfalls
- check_fidelity_benchmarks function: compares current savings against age-based salary multiplier rules of thumb
- analyze_retirement function: primary engine evaluating retirement readiness, nest egg projections, and monthly gaps
- if __name__ == "__main__": local execution block validating projection calculations with sample data
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional

DEFAULT_INFLATION_RATE = 0.025
DEFAULT_NOMINAL_RETURN = 0.07
DEFAULT_SAFE_WITHDRAWAL_RATE = 0.04
DEFAULT_RETIREMENT_AGE = 67


@dataclass
class RetirementAccount:
    name: str
    current_balance: float
    monthly_contribution: float
    account_type: str  # '401K', 'ROTH_IRA', 'TRADITIONAL_IRA', 'TAXABLE'
    employer_match_rate: float = 0.0  # e.g., 0.50 for a 50% match
    employer_match_cap: float = 0.0  # e.g., 0.06 for a match up to 6% of salary


def calculate_real_rate_of_return(
        nominal_return: float = DEFAULT_NOMINAL_RETURN,
        inflation_rate: float = DEFAULT_INFLATION_RATE,
) -> float:
    return ((1 + nominal_return) / (1 + inflation_rate)) - 1


def calculate_future_value_lump_sum(
        present_value: float,
        annual_rate: float,
        years: float,
) -> float:
    if years <= 0:
        return present_value
    return present_value * ((1 + annual_rate) ** years)


def calculate_future_value_annuity(
        monthly_payment: float,
        annual_rate: float,
        years: float,
) -> float:
    if years <= 0 or monthly_payment <= 0:
        return 0.0

    monthly_rate = annual_rate / 12
    total_months = years * 12

    if monthly_rate == 0:
        return monthly_payment * total_months

    return monthly_payment * (((1 + monthly_rate) ** total_months - 1) / monthly_rate)


def calculate_required_monthly_savings(
        target_amount: float,
        current_balance: float,
        annual_rate: float,
        years: float,
) -> float:
    if years <= 0:
        return max(0.0, target_amount - current_balance)

    future_lump_sum = calculate_future_value_lump_sum(current_balance, annual_rate, years)
    remaining_target = target_amount - future_lump_sum

    if remaining_target <= 0:
        return 0.0

    monthly_rate = annual_rate / 12
    total_months = years * 12

    if monthly_rate == 0:
        return remaining_target / total_months

    return remaining_target * (monthly_rate / (((1 + monthly_rate) ** total_months) - 1))


def check_fidelity_benchmarks(
        current_age: int,
        annual_gross_income: float,
        current_savings: float,
) -> Dict[str, Any]:
    benchmarks = [
        (30, 1.0),
        (40, 3.0),
        (50, 6.0),
        (60, 8.0),
        (67, 10.0),
    ]

    target_multiplier = 0.0
    for age, mult in benchmarks:
        if current_age >= age:
            target_multiplier = mult

    target_savings = annual_gross_income * target_multiplier
    current_multiplier = round(current_savings / annual_gross_income, 2) if annual_gross_income > 0 else 0.0

    return {
        "current_multiplier": current_multiplier,
        "target_multiplier": target_multiplier,
        "target_savings_for_age": round(target_savings, 2),
        "is_on_track": current_savings >= target_savings,
    }


def analyze_retirement(
        current_age: int,
        annual_gross_income: float,
        accounts: List[RetirementAccount],
        target_retirement_age: int = DEFAULT_RETIREMENT_AGE,
        desired_annual_retirement_expenses: Optional[float] = None,
        nominal_return: float = DEFAULT_NOMINAL_RETURN,
        inflation_rate: float = DEFAULT_INFLATION_RATE,
        safe_withdrawal_rate: float = DEFAULT_SAFE_WITHDRAWAL_RATE,
) -> Dict[str, Any]:
    years_to_retirement = max(0, target_retirement_age - current_age)
    real_rate = calculate_real_rate_of_return(nominal_return, inflation_rate)

    total_current_balance = sum(acc.current_balance for acc in accounts)
    total_user_monthly_contrib = sum(acc.monthly_contribution for acc in accounts)

    monthly_gross_income = annual_gross_income / 12 if annual_gross_income > 0 else 0.0
    total_employer_monthly_match = 0.0
    match_details = []

    for acc in accounts:
        if acc.employer_match_rate > 0 and acc.employer_match_cap > 0 and monthly_gross_income > 0:
            matchable_income = monthly_gross_income * acc.employer_match_cap
            actual_matchable_contrib = min(acc.monthly_contribution, matchable_income)
            monthly_match = actual_matchable_contrib * acc.employer_match_rate
            total_employer_monthly_match += monthly_match

            extra_needed = max(0.0, matchable_income - acc.monthly_contribution)
            match_details.append({
                "account": acc.name,
                "match_rate": acc.employer_match_rate,
                "match_cap_pct_of_salary": acc.employer_match_cap,
                "contribution_for_full_match": round(matchable_income, 2),
                "current_contribution": round(acc.monthly_contribution, 2),
                "extra_contribution_needed": round(extra_needed, 2),
                "monthly_match_received": round(monthly_match, 2),
                "monthly_match_forgone": round(extra_needed * acc.employer_match_rate, 2),
            })

    total_monthly_contribution = total_user_monthly_contrib + total_employer_monthly_match

    projected_lump_sum_fv = calculate_future_value_lump_sum(total_current_balance, real_rate, years_to_retirement)
    projected_annuity_fv = calculate_future_value_annuity(total_monthly_contribution, real_rate, years_to_retirement)
    total_projected_nest_egg = projected_lump_sum_fv + projected_annuity_fv

    if desired_annual_retirement_expenses is None or desired_annual_retirement_expenses <= 0:
        desired_annual_retirement_expenses = annual_gross_income * 0.80

    target_nest_egg = desired_annual_retirement_expenses / safe_withdrawal_rate

    portfolio_shortfall = max(0.0, target_nest_egg - total_projected_nest_egg)
    required_total_monthly_savings = calculate_required_monthly_savings(
        target_nest_egg, total_current_balance, real_rate, years_to_retirement
    )
    monthly_contribution_shortfall = max(0.0, required_total_monthly_savings - total_monthly_contribution)
    if years_to_retirement <= 0:
        # Already at/after target retirement age: more monthly saving can't close the gap in time,
        # and the lump-sum remainder must not be reported as a "monthly" amount.
        required_total_monthly_savings = 0.0
        monthly_contribution_shortfall = 0.0

    benchmark_status = check_fidelity_benchmarks(current_age, annual_gross_income, total_current_balance)

    if total_projected_nest_egg >= target_nest_egg:
        status = "On Track"
    elif total_projected_nest_egg >= (target_nest_egg * 0.75):
        status = "Lagging Slightly"
    else:
        status = "At Risk"

    return {
        "current_age": current_age,
        "target_retirement_age": target_retirement_age,
        "years_to_retirement": years_to_retirement,
        "real_rate_of_return": round(real_rate, 4),
        "total_current_balance": round(total_current_balance, 2),
        "total_user_monthly_contribution": round(total_user_monthly_contrib, 2),
        "total_employer_monthly_match": round(total_employer_monthly_match, 2),
        "total_monthly_contribution": round(total_monthly_contribution, 2),
        "total_projected_nest_egg": round(total_projected_nest_egg, 2),
        "target_nest_egg": round(target_nest_egg, 2),
        "portfolio_shortfall": round(portfolio_shortfall, 2),
        "required_total_monthly_savings": round(required_total_monthly_savings, 2),
        "monthly_contribution_shortfall": round(monthly_contribution_shortfall, 2),
        "status": status,
        "age_benchmark_evaluation": benchmark_status,
        "employer_match_analysis": match_details,
        "total_extra_contribution_for_full_match": round(sum(m["extra_contribution_needed"] for m in match_details), 2),
        "total_monthly_match_forgone": round(sum(m["monthly_match_forgone"] for m in match_details), 2),
    }
