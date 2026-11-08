"""
Turns a financial-health report into a prioritised action plan.

BUDGET WATERFALL: every dollar of monthly surplus is assigned at most once. Actions are ordered by
priority (ties keep the order below, which is the classic "order of operations": starter
emergency fund -> free employer match -> toxic debt -> full emergency fund -> retirement ...).
Each action states the `monthly_need` it would ideally receive and the `target_monthly_allocation`
the surplus can actually fund after higher-priority actions. Anything the surplus can't cover is
reported as `unfunded_monthly_needs`.
"""
from dataclasses import dataclass, asdict
from typing import Dict, Any, List, Optional

# Pace used to size each need: how many months to clear the gap.
STARTER_FUND_MONTHS = 3        # reach 1 month of expenses in 3 months
TOXIC_DEBT_PAYOFF_MONTHS = 12  # clear high-interest balances in a year
EMERGENCY_FUND_MONTHS = 12     # fill the rest of the emergency fund in a year
HEALTH_RESERVE_MONTHS = 12


@dataclass
class ActionItem:
    priority: int  # 1 = Critical, 2 = High, 3 = Medium, 4 = Low
    category: str  # 'EMERGENCY', 'DEBT', 'RETIREMENT', 'INSURANCE', 'INVESTMENT', 'SAVINGS'
    title: str
    action_description: str
    target_monthly_allocation: float   # what the surplus can fund after higher-priority actions
    impacted_metric: str
    monthly_need: float = 0.0          # what this action would ideally receive per month


def _usd(x: float) -> str:
    return f"${x:,.2f}"


def generate_recommendations(health_report: Dict[str, Any]) -> Dict[str, Any]:
    summary = health_report.get("health_summary", {})
    domains = health_report.get("domain_analyses", {})

    savings = domains.get("savings", {})
    emergency = domains.get("emergency_fund", {})
    debt = domains.get("debt") or {}
    retirement = domains.get("retirement", {})
    insurance = domains.get("insurance", {})
    investment = domains.get("investment", {})

    monthly_surplus = savings.get("post_tax_surplus", 0.0)
    items: List[ActionItem] = []

    # 1. Spending more than you earn: nothing else is fundable until this is solved.
    if monthly_surplus < 0:
        deficit = -monthly_surplus
        items.append(ActionItem(
            priority=1, category="SAVINGS", title="Close Your Monthly Cash-Flow Deficit",
            action_description=(f"Your expenses and debt payments exceed your take-home pay by {_usd(deficit)}/mo. "
                                "Reduce spending or raise income before directing money to any other goal."),
            target_monthly_allocation=0.0, impacted_metric="Savings Rate Sub-Score", monthly_need=round(deficit, 2)))

    # 2. Debts whose payment doesn't even cover the interest are growing every month.
    unpayable = debt.get("unpayable_debts", [])
    if unpayable:
        gap = sum(d.get("payment_gap", 0.0) for d in unpayable)
        names = ", ".join(d["name"] for d in unpayable)
        items.append(ActionItem(
            priority=1, category="DEBT", title="Payments Don't Cover Interest",
            action_description=(f"Your payment on {names} is smaller than the monthly interest, so the balance grows "
                                f"every month. Raise the payment by at least {_usd(gap)}/mo, or contact the lender "
                                "about a hardship or refinance plan."),
            target_monthly_allocation=0.0, impacted_metric="Debt Service Sub-Score", monthly_need=round(gap, 2)))

    # 3. Starter emergency fund.
    current_months = emergency.get("current_months_covered", 0.0)
    base_expense = emergency.get("base_monthly_expense", 0.0)
    starter_gap = max(0.0, base_expense - emergency.get("current_liquid_savings", 0.0))
    if base_expense > 0 and current_months < 1.0:
        items.append(ActionItem(
            priority=1, category="EMERGENCY", title="Build Starter Emergency Fund",
            action_description=(f"Build up to at least 1 month of expenses ({_usd(base_expense)}) in liquid cash; "
                                f"you are {_usd(starter_gap)} short."),
            target_monthly_allocation=0.0, impacted_metric="Emergency Reserve Sub-Score",
            monthly_need=round(starter_gap / STARTER_FUND_MONTHS, 2)))

    # 4. Free money: employer match you aren't capturing.
    match_extra = retirement.get("total_extra_contribution_for_full_match", 0.0)
    match_forgone = retirement.get("total_monthly_match_forgone", 0.0)
    if match_extra > 0:
        items.append(ActionItem(
            priority=1, category="RETIREMENT", title="Capture Your Full Employer Match",
            action_description=(f"Raising your retirement contribution by {_usd(match_extra)}/mo would earn about "
                                f"{_usd(match_forgone)}/mo in employer match you are currently leaving unclaimed. "
                                "A match is an immediate, guaranteed return."),
            target_monthly_allocation=0.0, impacted_metric="Retirement Progress Sub-Score",
            monthly_need=round(match_extra, 2)))

    # 5. High-interest debt.
    if debt.get("has_high_interest_debt"):
        toxic_balance = debt.get("toxic_balance") or sum(d["balance"] for d in debt.get("high_interest_debts", []))
        items.append(ActionItem(
            priority=1, category="DEBT", title="Accelerate High-Interest Debt Payoff",
            action_description=(f"High-interest debt detected (>8% APR) totalling {_usd(toxic_balance)}. Pay extra on the "
                                "highest-APR balance first (Debt Avalanche) while keeping minimums on the rest."),
            target_monthly_allocation=0.0, impacted_metric="Debt Service Sub-Score",
            monthly_need=round(toxic_balance / TOXIC_DEBT_PAYOFF_MONTHS, 2)))

    # 6. Finish the emergency fund (after the starter step).
    emergency_shortfall = emergency.get("shortfall", 0.0)
    if emergency_shortfall > 0 and current_months >= 1.0:
        items.append(ActionItem(
            priority=2, category="EMERGENCY", title="Build Full Emergency Reserves",
            action_description=(f"Your emergency fund is short by {_usd(emergency_shortfall)}. Allocate regular savings "
                                f"to reach your {emergency.get('target_months', 6.0)}-month safety net."),
            target_monthly_allocation=0.0, impacted_metric="Emergency Reserve Sub-Score",
            monthly_need=round(emergency_shortfall / EMERGENCY_FUND_MONTHS, 2)))

    # 7. Retirement gap, net of what the employer-match step already closes.
    contrib_shortfall = retirement.get("monthly_contribution_shortfall", 0.0)
    remaining_retirement_gap = max(0.0, contrib_shortfall - match_extra - match_forgone)
    if remaining_retirement_gap > 0:
        items.append(ActionItem(
            priority=3, category="RETIREMENT", title="Close Retirement Contribution Gap",
            action_description=(f"Increase total retirement contributions by {_usd(remaining_retirement_gap)}/mo to stay on "
                                f"track for a target nest egg of {_usd(retirement.get('target_nest_egg', 0.0))}."),
            target_monthly_allocation=0.0, impacted_metric="Retirement Progress Sub-Score",
            monthly_need=round(remaining_retirement_gap, 2)))

    # 8. Insurance.
    health = insurance.get("health_insurance", {})
    if health.get("is_uninsured"):
        items.append(ActionItem(
            priority=1, category="INSURANCE", title="Obtain Health Insurance Coverage",
            action_description=("No health insurance was found. A single serious illness or accident can create "
                                "debts far larger than any other risk here; check employer, marketplace or Medicaid options."),
            target_monthly_allocation=0.0, impacted_metric="Insurance Protection Sub-Score"))
    elif health.get("shortfall", 0.0) > 0:
        items.append(ActionItem(
            priority=3, category="INSURANCE", title="Fund Your Health Out-of-Pocket Reserve",
            action_description=(f"Your health plan's out-of-pocket exposure is {_usd(health.get('max_out_of_pocket_limit', 0.0))} but only "
                                f"{_usd(health.get('liquid_health_reserves', 0.0))} is set aside (an HSA is ideal). "
                                f"Close the {_usd(health['shortfall'])} gap."),
            target_monthly_allocation=0.0, impacted_metric="Insurance Protection Sub-Score",
            monthly_need=round(health["shortfall"] / HEALTH_RESERVE_MONTHS, 2)))

    life_shortfall = insurance.get("life_insurance", {}).get("shortfall", 0.0)
    if life_shortfall > 0:
        items.append(ActionItem(
            priority=3, category="INSURANCE", title="Address Life Insurance Coverage Gap",
            action_description=(f"You have a life insurance coverage gap of {_usd(life_shortfall)}. Consider obtaining an "
                                "individual term life policy to protect dependents."),
            target_monthly_allocation=0.0, impacted_metric="Insurance Protection Sub-Score"))

    disability_shortfall = insurance.get("disability_insurance", {}).get("shortfall", 0.0)
    if disability_shortfall > 0:
        items.append(ActionItem(
            priority=3, category="INSURANCE", title="Supplement Disability Income Protection",
            action_description=(f"Your long-term disability benefit is underfunded by {_usd(disability_shortfall)}/mo "
                                "relative to the 65% gross income replacement target."),
            target_monthly_allocation=0.0, impacted_metric="Insurance Protection Sub-Score"))

    # 9. Idle cash and portfolio structure.
    cash_drag = emergency.get("cash_drag_amount", 0.0)
    if cash_drag > 0:
        items.append(ActionItem(
            priority=4, category="INVESTMENT", title="Deploy Excess Cash Reserves",
            action_description=(f"You hold {_usd(cash_drag)} beyond recommended cash reserves. Consider investing excess "
                                "funds into index funds to avoid purchasing power erosion."),
            target_monthly_allocation=0.0, impacted_metric="Investment Allocation Sub-Score"))

    if investment.get("status") == "Needs Rebalancing":
        items.append(ActionItem(
            priority=3, category="INVESTMENT", title="Rebalance Portfolio Allocation",
            action_description=("Portfolio asset weights have drifted significantly from target age/risk benchmarks. "
                                "Adjust future contributions to rebalance equities and bonds."),
            target_monthly_allocation=0.0, impacted_metric="Investment Allocation Sub-Score"))

    concentration = investment.get("concentration_analysis", {})
    flagged = concentration.get("flagged_single_stocks", [])
    if investment.get("concentration_penalty_points", 0.0) > 0:
        names = ", ".join(f"{f['name']} ({f['weight']:.0%})" for f in flagged)
        employer = concentration.get("employer_stock_exposure_pct", 0.0)
        extra = f" Employer stock alone is {employer:.0%} of your portfolio." if employer > 0.10 else ""
        items.append(ActionItem(
            priority=2 if employer > 0.20 else 3, category="INVESTMENT", title="Reduce Single-Stock Concentration",
            action_description=(f"Individual stocks make up too much of your portfolio: {names}.{extra} Spread new money "
                                "across diversified funds rather than adding to these positions."),
            target_monthly_allocation=0.0, impacted_metric="Investment Allocation Sub-Score"))

    # ---- the waterfall: sort by priority (stable, so the order above breaks ties), then hand out the surplus once
    items.sort(key=lambda x: x.priority)
    remaining = max(0.0, monthly_surplus)
    for item in items:
        if item.monthly_need > 0 and remaining > 0:
            funded = round(min(item.monthly_need, remaining), 2)
            item.target_monthly_allocation = funded
            remaining = round(remaining - funded, 2)

    total_allocated = round(sum(i.target_monthly_allocation for i in items), 2)
    unfunded = round(sum(max(0.0, i.monthly_need - i.target_monthly_allocation) for i in items), 2)

    return {
        "primary_bottleneck": summary.get("primary_bottleneck", "None"),
        "total_recommendations": len(items),
        "monthly_surplus": round(monthly_surplus, 2),
        "total_allocated": total_allocated,
        "unallocated_surplus": round(max(0.0, monthly_surplus) - total_allocated, 2),
        "unfunded_monthly_needs": unfunded,
        "action_plan": [asdict(item) for item in items],
    }
