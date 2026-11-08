"""
my notes:

- DEFAULT_HIGH_INTEREST_THRESHOLD constant: benchmark APR threshold (8.0%) above which debt is flagged as toxic/high-interest
- DebtItem dataclass: schema for individual debt accounts (name, balance, APR, minimum payment)
- calculate_dti function: computes Debt-to-Income ratio (gross income when provided, per lending standards)
- calculate_payoff_timeline function: calculates fixed amortization months and total interest for a single debt balance
- analyze_debts function: primary analysis engine computing aggregate debt load, high-interest exposure, and risk level
- toxic_debts filter: isolates debts with high APR to prioritize over lower-yielding investments
- dti_status classification if block: evaluates leverage risk (Low, Moderate, High Risk) based on DTI thresholds
- if __name__ == "__main__": example test case for verifying debt calculation logic
"""

import math
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

DEFAULT_HIGH_INTEREST_THRESHOLD = 0.08


@dataclass
class DebtItem:
    name: str
    balance: float
    apr: float
    minimum_payment: float


def calculate_dti(total_monthly_debt_payments: float, net_monthly_income: float) -> float:
    if net_monthly_income <= 0:
        return 0.0
    return round(total_monthly_debt_payments / net_monthly_income, 4)


def calculate_payoff_timeline(balance: float, apr: float, monthly_payment: float) -> Dict[str, Any]:
    if balance <= 0:
        return {"months": 0.0, "total_interest": 0.0, "is_payable": True}

    monthly_rate = apr / 12.0

    if monthly_rate == 0:
        if monthly_payment <= 0:
            return {"months": float("inf"), "total_interest": 0.0, "is_payable": False}
        months = math.ceil(balance / monthly_payment)
        return {"months": months, "total_interest": 0.0, "is_payable": True}

    first_month_interest = balance * monthly_rate

    if monthly_payment <= first_month_interest:
        return {"months": float("inf"), "total_interest": float("inf"), "is_payable": False}

    num_months = -math.log(1 - (monthly_rate * balance) / monthly_payment) / math.log(1 + monthly_rate)
    num_months = math.ceil(num_months)
    total_paid = num_months * monthly_payment
    total_interest = total_paid - balance

    return {
        "months": num_months,
        "total_interest": round(total_interest, 2),
        "is_payable": True,
    }


def analyze_debts(
        debts: List[DebtItem],
        net_monthly_income: float,
        high_interest_threshold: float = DEFAULT_HIGH_INTEREST_THRESHOLD,
        gross_monthly_income: Optional[float] = None,) -> Dict[str, Any]:
    # The 20% / 36% DTI bands below are the lending-industry standard, which is measured against
    # GROSS income. Use gross when supplied; fall back to net (stricter) otherwise.
    if gross_monthly_income is not None and gross_monthly_income > 0:
        dti_income, dti_basis = gross_monthly_income, "gross"
    else:
        dti_income, dti_basis = net_monthly_income, "net"

    if not debts:
        return {
            "total_debt_balance": 0.0,
            "total_minimum_payments": 0.0,
            "dti_ratio": 0.0,
            "dti_status": "Low Risk",
            "dti_basis": dti_basis,
            "has_high_interest_debt": False,
            "high_interest_debts": [],
            "toxic_balance": 0.0,
            "toxic_balance_pct_of_income": 0.0,
            "has_unpayable_debt": False,
            "unpayable_debts": [],
            "debt_summaries": [],
            "total_estimated_interest": 0.0,
            "longest_payoff_months": 0.0,
        }

    total_balance = sum(d.balance for d in debts)
    total_min_payments = sum(d.minimum_payment for d in debts)

    dti_ratio = calculate_dti(total_min_payments, dti_income)
    if dti_ratio <= 0.20:
        dti_status = "Low Risk"
    elif dti_ratio <= 0.36:
        dti_status = "Moderate Risk"
    else:
        dti_status = "High Risk"

    toxic_debts = [
        {
            "name": d.name,
            "balance": d.balance,
            "apr": d.apr,
            "minimum_payment": d.minimum_payment,
        }
        for d in debts
        if d.apr >= high_interest_threshold
    ]

    toxic_balance = sum(t["balance"] for t in toxic_debts)
    annual_income = dti_income * 12.0
    toxic_pct_of_income = round(toxic_balance / annual_income, 4) if annual_income > 0 else 0.0

    individual_summaries = []
    unpayable_debts = []
    total_estimated_interest = 0.0
    longest_payoff_months = 0.0

    for d in debts:
        timeline = calculate_payoff_timeline(d.balance, d.apr, d.minimum_payment)

        if timeline["is_payable"] and timeline["months"] != float("inf"):
            total_estimated_interest += timeline["total_interest"]
            longest_payoff_months = max(longest_payoff_months, timeline["months"])

        if not timeline["is_payable"] and d.balance > 0:
            monthly_interest = d.balance * d.apr / 12.0
            unpayable_debts.append({
                "name": d.name,
                "balance": d.balance,
                "minimum_payment": d.minimum_payment,
                "monthly_interest": round(monthly_interest, 2),
                "payment_gap": round(max(0.0, monthly_interest - d.minimum_payment), 2),
            })

        individual_summaries.append({
            "name": d.name,
            "balance": d.balance,
            "apr": d.apr,
            "minimum_payment": d.minimum_payment,
            "is_high_interest": d.apr >= high_interest_threshold,
            "months_to_payoff": timeline["months"],
            "estimated_interest": timeline["total_interest"],
            "is_payable": timeline["is_payable"],
        })

    return {
        "total_debt_balance": round(total_balance, 2),
        "total_minimum_payments": round(total_min_payments, 2),
        "dti_ratio": dti_ratio,
        "dti_status": dti_status,
        "dti_basis": dti_basis,
        "has_high_interest_debt": len(toxic_debts) > 0,
        "high_interest_debts": toxic_debts,
        "toxic_balance": round(toxic_balance, 2),
        "toxic_balance_pct_of_income": toxic_pct_of_income,
        "has_unpayable_debt": len(unpayable_debts) > 0,
        "unpayable_debts": unpayable_debts,
        "debt_summaries": individual_summaries,
        "total_estimated_interest": round(total_estimated_interest, 2),
        "longest_payoff_months": longest_payoff_months,
    }
