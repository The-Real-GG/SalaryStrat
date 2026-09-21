import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from backend.app.classes.debt_item import DebtItem
from backend.app.classes.roth_ira import RothIRA
from backend.app.financial_engine.debt_analysis import *
from backend.app.financial_engine.emergency_fund import *


@dataclass
class Financial_Portfolio:
    owner_name: str
    net_monthly_income: float
    current_liquid_savings: float
    monthly_expenses: float
    essential_monthly_expenses: Optional[float] = None
    job_stability: str = "STABLE"

    roth_ira: Optional[Any] = None
    taxable_investments: float = 0.0
    debts: List[Any] = field(default_factory=list)
    monthly_emergency_savings_allocation: float = 0.0

    @property
    def total_liquid_assets(self) -> float:
        return self.current_liquid_savings

    @property
    def total_investment_assets(self) -> float:
        roth_balance = self.roth_ira.total_balance if self.roth_ira else 0.0
        return roth_balance + self.taxable_investments

    @property
    def total_assets(self) -> float:
        return self.total_liquid_assets + self.total_investment_assets

    @property
    def total_liabilities(self) -> float:
        return sum(d.balance for d in self.debts)

    @property
    def net_worth(self) -> float:
        return self.total_assets - self.total_liabilities

    def evaluate_emergency_reserves(self) -> Dict[str, Any]:
        return calculate_emergency_fund_metrics(
            current_liquid_savings=self.current_liquid_savings,
            monthly_expenses=self.monthly_expenses,
            essential_monthly_expenses=self.essential_monthly_expenses,
            monthly_allocated_savings=self.monthly_emergency_savings_allocation,
            job_stability=self.job_stability,
        )

    def evaluate_debts(self) -> Dict[str, Any]:
        return analyze_debts(
            debts=self.debts,
            net_monthly_income=self.net_monthly_income,
        )

    def generate_financial_health_report(self) -> Dict[str, Any]:
        emergency_analysis = self.evaluate_emergency_reserves()
        debt_analysis = self.evaluate_debts()

        return {
            "owner": self.owner_name,
            "net_worth": round(self.net_worth, 2),
            "total_assets": round(self.total_assets, 2),
            "total_liabilities": round(self.total_liabilities, 2),
            "asset_allocation": {
                "liquid_cash_percent": round((self.total_liquid_assets / self.total_assets) * 100,
                                             2) if self.total_assets > 0 else 0.0,
                "investments_percent": round((self.total_investment_assets / self.total_assets) * 100,
                                             2) if self.total_assets > 0 else 0.0,
            },
            "emergency_fund_summary": {
                "status": emergency_analysis["status"],
                "months_covered": emergency_analysis["current_months_covered"],
                "shortfall": emergency_analysis["shortfall"],
                "cash_drag_amount": emergency_analysis["cash_drag_amount"],
            },
            "debt_summary": {
                "dti_ratio": debt_analysis["dti_ratio"],
                "dti_status": debt_analysis["dti_status"],
                "has_toxic_debt": debt_analysis["has_high_interest_debt"],
                "total_estimated_interest": debt_analysis["total_estimated_interest"],
            },
        }

#TESTING
if __name__ == "__main__":
    user_roth = RothIRA(
        owner_birthdate=datetime.date(1992, 5, 15),
        open_date=datetime.date(2019, 3, 1),
    )
    user_roth.contribute(6000.0)
    user_roth.earnings_balance = 1200.0

    user_debts = [
        DebtItem(name="Credit Card", balance=3200.0, apr=0.2299, minimum_payment=110.0),
        DebtItem(name="Auto Loan", balance=9500.0, apr=0.048, minimum_payment=230.0),
    ]

    portfolio = Financial_Portfolio(
        owner_name="Alex",
        net_monthly_income=5200.0,
        current_liquid_savings=12000.0,
        monthly_expenses=3400.0,
        essential_monthly_expenses=2600.0,
        job_stability="STABLE",
        roth_ira=user_roth,
        taxable_investments=15000.0,
        debts=user_debts,
        monthly_emergency_savings_allocation=300.0,
    )

    # Output Master Health Report
    report = portfolio.generate_financial_health_report()
    print("--- Master Portfolio Health Report ---")
    for section, content in report.items():
        print(f"{section}: {content}")