"""Importing this package registers every table on Base.metadata (Alembic and tests rely on it)."""
from backend.app.models.user import User
from backend.app.models.portfolio import (Asset, CashAccount, Debt, ExpenseItem, Expenses, Goal, Income,
                                          IncomeEarner, InsurancePolicy, InvestmentAccount, InvestmentHolding,
                                          KellyAssumptions, Portfolio, PreTaxContribution, ResourceLink, TaxProfile)
from backend.app.models.roth_ira import RothIRAAccount
from backend.app.models.analysis import AgentUsage, AnalysisSnapshot, WellbeingResponse

__all__ = ["User", "Portfolio", "Income", "IncomeEarner", "Expenses", "ExpenseItem", "CashAccount", "Debt", "InvestmentAccount",
           "InvestmentHolding", "PreTaxContribution", "InsurancePolicy", "Asset", "Goal", "TaxProfile", "ResourceLink", "KellyAssumptions",
           "RothIRAAccount", "AnalysisSnapshot", "WellbeingResponse", "AgentUsage"]