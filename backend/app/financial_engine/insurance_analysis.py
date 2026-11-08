"""
my notes:

- DEFAULT_LIFE_INCOME_MULTIPLIER constant: fallback target multiplier (10x gross annual income) for life insurance
- DEFAULT_LTD_REPLACEMENT_RATE constant: standard long-term disability income replacement target rate (65%)
- calculate_life_insurance_need function: computes required life insurance coverage using DIME methodology or fallback rule
- calculate_disability_need function: evaluates long-term disability income protection gaps against monthly gross income
- calculate_health_out_of_pocket_gap function: evaluates liquid reserves against maximum health policy out-of-pocket limits
- calculate_insurance_metrics function: primary engine aggregating life, disability, and health protection gap calculations
- if __name__ == "__main__": local execution block validating risk protection calculations with sample scenario data
"""

from typing import Dict, Any, Optional

DEFAULT_LIFE_INCOME_MULTIPLIER = 10.0
DEFAULT_LTD_REPLACEMENT_RATE = 0.65


def calculate_life_insurance_need(
    gross_annual_income: float,
    num_dependents: int = 0,
    consumer_debt: float = 0.0,
    mortgage_balance: float = 0.0,
    education_fund_goal: float = 0.0,
    income_replacement_years: int = 10,
    existing_life_coverage: float = 0.0,
) -> Dict[str, Any]:
    has_dependents = num_dependents > 0
    has_liabilities = consumer_debt > 0 or mortgage_balance > 0

    if has_dependents:
        # DIME method: income replacement for dependents + debts + education.
        life_target = (
            consumer_debt
            + mortgage_balance
            + education_fund_goal
            + gross_annual_income * income_replacement_years
        )
        calculation_method = "DIME Method"
    elif has_liabilities:
        # Nobody depends on this income, so no income replacement; only cover debts that could
        # fall on a co-signer or family.
        life_target = consumer_debt + mortgage_balance
        calculation_method = "Debt Coverage (No Dependents)"
    else:
        life_target = 0.0
        calculation_method = "Not Required"

    if life_target <= 0:
        life_shortfall = 0.0
        life_status = "Sufficient (No Dependents or Liabilities)"
    else:
        life_shortfall = max(0.0, life_target - existing_life_coverage)
        if life_shortfall == 0.0:
            life_status = "Fully Covered"
        elif existing_life_coverage > 0:
            life_status = "Partially Covered"
        else:
            life_status = "Critical Coverage Gap"

    return {
        "target_coverage": round(life_target, 2),
        "existing_coverage": round(existing_life_coverage, 2),
        "shortfall": round(life_shortfall, 2),
        "status": life_status,
        "calculation_method": calculation_method,
    }


def calculate_disability_need(
    gross_annual_income: float,
    existing_monthly_disability_benefit: float = 0.0,
) -> Dict[str, Any]:
    monthly_gross_income = gross_annual_income / 12.0 if gross_annual_income > 0 else 0.0
    target_ltd_benefit = monthly_gross_income * DEFAULT_LTD_REPLACEMENT_RATE
    disability_shortfall = max(0.0, target_ltd_benefit - existing_monthly_disability_benefit)

    if disability_shortfall == 0.0:
        disability_status = "Healthy"
    elif existing_monthly_disability_benefit > 0:
        disability_status = "Underinsured"
    else:
        disability_status = "Uninsured Gap"

    return {
        "target_monthly_benefit": round(target_ltd_benefit, 2),
        "existing_monthly_benefit": round(existing_monthly_disability_benefit, 2),
        "shortfall": round(disability_shortfall, 2),
        "status": disability_status,
    }


def calculate_health_out_of_pocket_gap(
    health_max_out_of_pocket: float = 0.0,
    liquid_health_reserves: float = 0.0,
    has_health_coverage: Optional[bool] = None,
) -> Dict[str, Any]:
    """has_health_coverage: True/False if known (False = no health policy at all); None = unknown."""
    health_shortfall = max(0.0, health_max_out_of_pocket - liquid_health_reserves)

    if has_health_coverage is False:
        health_status = "No Health Coverage"
    elif health_max_out_of_pocket == 0.0:
        health_status = "No Policy Limit Specified"
    elif health_shortfall == 0.0:
        health_status = "Fully Reserve Funded"
    else:
        health_status = "Out-of-Pocket Liquidity Gap"

    return {
        "max_out_of_pocket_limit": round(health_max_out_of_pocket, 2),
        "liquid_health_reserves": round(liquid_health_reserves, 2),
        "shortfall": round(health_shortfall, 2),
        "status": health_status,
        "is_uninsured": has_health_coverage is False,
    }


def calculate_insurance_metrics(
    gross_annual_income: float,
    num_dependents: int = 0,
    consumer_debt: float = 0.0,
    mortgage_balance: float = 0.0,
    education_fund_goal: float = 0.0,
    income_replacement_years: int = 10,
    existing_life_coverage: float = 0.0,
    existing_monthly_disability_benefit: float = 0.0,
    health_max_out_of_pocket: float = 0.0,
    liquid_health_reserves: float = 0.0,
    has_health_coverage: Optional[bool] = None,
) -> Dict[str, Any]:
    if gross_annual_income <= 0:
        return {
            "coverage_adequacy_pct": None,      # not scoreable without an income
            "life_insurance": {
                "target_coverage": 0.0,
                "shortfall": 0.0,
                "status": "No Income Data",
            },
            "disability_insurance": {
                "target_monthly_benefit": 0.0,
                "shortfall": 0.0,
                "status": "No Income Data",
            },
            "health_insurance": {
                "max_out_of_pocket": 0.0,
                "shortfall": 0.0,
                "status": "No Expense Data",
            },
        }

    life_res = calculate_life_insurance_need(
        gross_annual_income=gross_annual_income,
        num_dependents=num_dependents,
        consumer_debt=consumer_debt,
        mortgage_balance=mortgage_balance,
        education_fund_goal=education_fund_goal,
        income_replacement_years=income_replacement_years,
        existing_life_coverage=existing_life_coverage,
    )

    disability_res = calculate_disability_need(
        gross_annual_income=gross_annual_income,
        existing_monthly_disability_benefit=existing_monthly_disability_benefit,
    )

    health_res = calculate_health_out_of_pocket_gap(
        health_max_out_of_pocket=health_max_out_of_pocket,
        liquid_health_reserves=liquid_health_reserves,
        has_health_coverage=has_health_coverage,
    )

    life_ratio = 1.0 if life_res["target_coverage"] <= 0 else min(1.0, life_res["existing_coverage"] / life_res["target_coverage"])
    disability_ratio = 1.0 if disability_res["target_monthly_benefit"] <= 0 else min(1.0, disability_res["existing_monthly_benefit"] / disability_res["target_monthly_benefit"])
    if health_res["is_uninsured"]:
        health_ratio = 0.0          # no coverage at all must never earn full credit
    elif health_res["max_out_of_pocket_limit"] <= 0:
        health_ratio = 1.0
    else:
        health_ratio = min(1.0, health_res["liquid_health_reserves"] / health_res["max_out_of_pocket_limit"])

    coverage_adequacy_pct = round((life_ratio + disability_ratio + health_ratio) / 3.0, 4)

    return {
        "coverage_adequacy_pct": coverage_adequacy_pct,
        "life_insurance": life_res,
        "disability_insurance": disability_res,
        "health_insurance": health_res,
    }
