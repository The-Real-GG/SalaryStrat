"""
my notes:

- DEFAULT_EQUITY_BASE_AGE constant: base age constant (110) used in standard asset allocation formula (110 - Age)
- DEFAULT_SINGLE_STOCK_THRESHOLD constant: limit (10.0% of portfolio) above which a single stock balance triggers concentration risk
- ASSET_CLASS_RETURNS constant: baseline return assumptions for Equities (7.5%), Fixed Income (3.5%), Cash (2.0%), and Other (4.0%)
- InvestmentHolding dataclass: schema for single holdings (name, category, value, ticker, is_employer_stock)
- calculate_target_allocation function: computes recommended stock/bond balance based on user age and risk tolerance
- calculate_hhi_concentration function: computes Herfindahl-Hirschman Index (HHI) and detects single-holding/employer exposure
- analyze_investments function: primary engine evaluating portfolio allocation drift, expected returns, and diversification risks
- if __name__ == "__main__": local test execution verifying investment analysis calculations
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional

DEFAULT_EQUITY_BASE_AGE = 110
DEFAULT_SINGLE_STOCK_THRESHOLD = 0.10
DEFAULT_HHI_THRESHOLD = 0.25
CONCENTRATION_PENALTY_PER_EXCESS = 50.0   # points lost per 100% of portfolio held above the single-stock threshold
MAX_CONCENTRATION_PENALTY = 30.0

ASSET_CLASS_RETURNS = {
    "EQUITIES": 0.075,  # 7.5% expected annual return
    "FIXED_INCOME": 0.035,  # 3.5% expected annual return
    "CASH": 0.020,  # 2.0% expected annual return
    "OTHER": 0.040,  # 4.0% expected annual return
}

RISK_ADJUSTMENTS = {
    "CONSERVATIVE": -0.10,
    "MODERATE": 0.0,
    "AGGRESSIVE": 0.10,
}


@dataclass
class InvestmentHolding:
    name: str
    value: float
    category: str  # 'EQUITIES', 'FIXED_INCOME', 'CASH', 'OTHER'
    ticker: Optional[str] = None
    is_employer_stock: bool = False
    is_diversified: bool = False   # True for index funds / ETFs / mutual funds; False for individual stocks


def calculate_target_allocation(age: int, risk_tolerance: str = "MODERATE") -> Dict[str, float]:
    risk_adj = RISK_ADJUSTMENTS.get(risk_tolerance.upper(), 0.0)

    base_equity = (DEFAULT_EQUITY_BASE_AGE - age) / 100.0
    target_equity = min(1.0, max(0.20, base_equity + risk_adj))

    target_fixed_income = round(1.0 - target_equity, 4)
    target_equity = round(target_equity, 4)

    return {
        "EQUITIES": target_equity,
        "FIXED_INCOME": target_fixed_income,
        "CASH": 0.0,
        "OTHER": 0.0,
    }


def calculate_hhi_concentration(holdings: List[InvestmentHolding], total_value: float) -> Dict[str, Any]:
    empty = {
        "hhi_index": 0.0,
        "is_concentrated": False,
        "flagged_single_stocks": [],
        "employer_stock_exposure_pct": 0.0,
        "excess_single_stock_weight": 0.0,
    }
    if total_value <= 0:
        return empty

    hhi_sum = 0.0
    flagged_single_stocks = []
    employer_stock_total = 0.0
    excess_weight = 0.0

    for holding in holdings:
        weight = holding.value / total_value
        if holding.is_employer_stock:
            employer_stock_total += holding.value

        # A diversified fund already spreads its money across hundreds of companies, so it is not a
        # single-company bet and must not count towards concentration.
        if holding.is_diversified and not holding.is_employer_stock:
            continue

        hhi_sum += weight ** 2
        if weight >= DEFAULT_SINGLE_STOCK_THRESHOLD and holding.category.upper() == "EQUITIES":
            flagged_single_stocks.append({
                "name": holding.name,
                "ticker": holding.ticker,
                "weight": round(weight, 4),
                "value": round(holding.value, 2),
            })
            excess_weight += weight - DEFAULT_SINGLE_STOCK_THRESHOLD

    return {
        "hhi_index": round(hhi_sum, 4),
        "is_concentrated": hhi_sum >= DEFAULT_HHI_THRESHOLD,
        "flagged_single_stocks": flagged_single_stocks,
        "employer_stock_exposure_pct": round(employer_stock_total / total_value, 4),
        "excess_single_stock_weight": round(excess_weight, 4),
    }


def calculate_concentration_penalty(concentration: Dict[str, Any]) -> float:
    """Score points lost for holding too much in individual stocks (0 to 30)."""
    excess = concentration.get("excess_single_stock_weight", 0.0)
    return round(min(MAX_CONCENTRATION_PENALTY, excess * CONCENTRATION_PENALTY_PER_EXCESS), 1)


def analyze_investments(
        holdings: List[InvestmentHolding],
        age: int,
        risk_tolerance: str = "MODERATE",
) -> Dict[str, Any]:
    total_portfolio_value = sum(h.value for h in holdings)

    if total_portfolio_value <= 0:
        return {
            "total_portfolio_value": 0.0,
            "actual_allocation": {"EQUITIES": 0.0, "FIXED_INCOME": 0.0, "CASH": 0.0, "OTHER": 0.0},
            "target_allocation": calculate_target_allocation(age, risk_tolerance),
            "expected_annual_return": 0.0,
            "allocation_drift": {},
            "target_alignment_pct": 0.0,
            "concentration_penalty_points": 0.0,
            "concentration_analysis": calculate_hhi_concentration([], 0.0),
            "status": "No Investment Data",
        }

    actual_totals = {"EQUITIES": 0.0, "FIXED_INCOME": 0.0, "CASH": 0.0, "OTHER": 0.0}
    for holding in holdings:
        cat = holding.category.upper() if holding.category.upper() in actual_totals else "OTHER"
        actual_totals[cat] += holding.value

    actual_weights = {
        cat: round(val / total_portfolio_value, 4)
        for cat, val in actual_totals.items()
    }

    targets = calculate_target_allocation(age, risk_tolerance)
    allocation_drift = {
        cat: round(actual_weights[cat] - targets.get(cat, 0.0), 4)
        for cat in actual_weights
    }

    total_absolute_drift = sum(abs(v) for v in allocation_drift.values())
    target_alignment_pct = max(0.0, 1.0 - (total_absolute_drift / 2.0))

    expected_return = sum(
        actual_weights[cat] * ASSET_CLASS_RETURNS.get(cat, 0.04)
        for cat in actual_weights
    )

    concentration = calculate_hhi_concentration(holdings, total_portfolio_value)
    concentration_penalty = calculate_concentration_penalty(concentration)

    equity_drift = abs(allocation_drift.get("EQUITIES", 0.0))
    if equity_drift <= 0.05 and not concentration["is_concentrated"]:
        status = "Balanced"
    elif equity_drift <= 0.15:
        status = "Moderate Drift"
    else:
        status = "Needs Rebalancing"

    return {
        "total_portfolio_value": round(total_portfolio_value, 2),
        "actual_allocation": actual_weights,
        "target_allocation": targets,
        "allocation_drift": allocation_drift,
        "target_alignment_pct": round(target_alignment_pct, 4),
        "concentration_penalty_points": concentration_penalty,
        "expected_annual_return": round(expected_return, 4),
        "concentration_analysis": concentration,
        "status": status,
    }
