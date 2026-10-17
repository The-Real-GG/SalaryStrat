from dataclasses import dataclass, asdict
from typing import Dict, Any, List, Optional


@dataclass
class ActionItem:
    priority: int  # 1 = Critical, 2 = High, 3 = Medium, 4 = Low
    category: str  # 'EMERGENCY', 'DEBT', 'RETIREMENT', 'INSURANCE', 'INVESTMENT', 'SAVINGS'
    title: str
    action_description: str
    target_monthly_allocation: float
    impacted_metric: str


def generate_recommendations(health_report: Dict[str, Any]) -> Dict[str, Any]:
    """Ingests the full report from financial_health.py and applies waterfall

    logic to produce ranked, actionable financial steps.
    """
    summary = health_report.get("health_summary", {})
    domains = health_report.get("domain_analyses", {})

    savings = domains.get("savings", {})
    emergency = domains.get("emergency_fund", {})
    debt = domains.get("debt")
    retirement = domains.get("retirement", {})
    insurance = domains.get("insurance", {})
    investment = domains.get("investment", {})

    monthly_surplus = savings.get("post_tax_surplus", 0.0)
    action_items: List[ActionItem] = []

    current_months = emergency.get("current_months_covered", 0.0)
    if current_months < 1.0 and monthly_surplus > 0:
        base_expense = emergency.get("base_monthly_expense", 0.0)
        starter_gap = max(0.0, base_expense - emergency.get("current_liquid_savings", 0.0))
        action_items.append(
            ActionItem(
                priority=1,
                category="EMERGENCY",
                title="Establish Starter Emergency Reserve",
                action_description=f"Direct ${min(monthly_surplus, starter_gap):,.2f}/mo into liquid cash until you hold at least 1 month of expenses (${base_expense:,.2f}).",
                target_monthly_allocation=round(min(monthly_surplus, starter_gap), 2),
                impacted_metric="Emergency Reserve Sub-Score",
            )
        )

    if debt and debt.get("has_high_interest_debt", False):
        total_interest = debt.get("total_estimated_interest", 0.0)
        action_items.append(
            ActionItem(
                priority=1,
                category="DEBT",
                title="Accelerate High-Interest Debt Payoff",
                action_description="High-interest debt detected (>8% APR). Allocate excess monthly surplus to pay off toxic balances using the Debt Avalanche method.",
                target_monthly_allocation=round(max(0.0, monthly_surplus), 2),
                impacted_metric="Debt Service & Leverage Sub-Score",
            )
        )

    emergency_shortfall = emergency.get("shortfall", 0.0)
    if current_months >= 1.0 and emergency_shortfall > 0:
        target_allocation = min(monthly_surplus, emergency_shortfall) if monthly_surplus > 0 else 0.0
        action_items.append(
            ActionItem(
                priority=2,
                category="EMERGENCY",
                title="Build Full Emergency Reserves",
                action_description=f"Your emergency fund is short by ${emergency_shortfall:,.2f}. Allocate regular savings to hit your {emergency.get('target_months', 6.0)}-month safety net.",
                target_monthly_allocation=round(target_allocation, 2),
                impacted_metric="Emergency Reserve Sub-Score",
            )
        )

    if retirement:
        contrib_shortfall = retirement.get("monthly_contribution_shortfall", 0.0)
        if contrib_shortfall > 0:
            action_items.append(
                ActionItem(
                    priority=3,
                    category="RETIREMENT",
                    title="Close Retirement Contribution Gap",
                    action_description=f"Increase total retirement contributions by ${contrib_shortfall:,.2f}/mo to stay on track for a target nest egg of ${retirement.get('target_nest_egg', 0.0):,.2f}.",
                    target_monthly_allocation=round(contrib_shortfall, 2),
                    impacted_metric="Retirement Progress Sub-Score",
                )
            )
          
    if insurance:
        life_shortfall = insurance.get("life_insurance", {}).get("shortfall", 0.0)
        if life_shortfall > 0:
            action_items.append(
                ActionItem(
                    priority=3,
                    category="INSURANCE",
                    title="Address Life Insurance Coverage Gap",
                    action_description=f"You have a life insurance coverage gap of ${life_shortfall:,.2f}. Consider obtaining an individual term life policy to protect dependents.",
                    target_monthly_allocation=0.0,
                    impacted_metric="Insurance Protection Sub-Score",
                )
            )

        disability_shortfall = insurance.get("disability_insurance", {}).get("shortfall", 0.0)
        if disability_shortfall > 0:
            action_items.append(
                ActionItem(
                    priority=3,
                    category="INSURANCE",
                    title="Supplement Disability Income Protection",
                    action_description=f"Your long-term disability benefit is underfunded by ${disability_shortfall:,.2f}/mo relative to the 65% gross income replacement target.",
                    target_monthly_allocation=0.0,
                    impacted_metric="Insurance Protection Sub-Score",
                )
            )

    if investment:
        cash_drag = emergency.get("cash_drag_amount", 0.0)
        if cash_drag > 0:
            action_items.append(
                ActionItem(
                    priority=4,
                    category="INVESTMENT",
                    title="Deploy Excess Idle Cash",
                    action_description=f"You hold ${cash_drag:,.2f} beyond recommended cash reserves. Consider investing excess funds into index funds to avoid purchasing power erosion.",
                    target_monthly_allocation=0.0,
                    impacted_metric="Investment Allocation Sub-Score",
                )
            )

        if investment.get("status") == "Needs Rebalancing":
            action_items.append(
                ActionItem(
                    priority=4,
                    category="INVESTMENT",
                    title="Rebalance Asset Allocation",
                    action_description="Portfolio asset weights have drifted significantly from target age/risk benchmarks. Adjust future contributions to rebalance equities and bonds.",
                    target_monthly_allocation=0.0,
                    impacted_metric="Investment Allocation Sub-Score",
                )
            )

    action_items.sort(key=lambda x: x.priority)

    return {
        "primary_bottleneck": summary.get("primary_bottleneck", "None"),
        "total_recommendations": len(action_items),
        "action_plan": [asdict(item) for item in action_items],
    }
