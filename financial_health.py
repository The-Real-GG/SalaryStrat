from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class PreTaxContributionSchema(BaseModel):
    name: str
    amount: float = Field(gt=0, description="Monthly contribution amount")
    category: str  # e.g., "401K", "HSA"

class RetirementAccountSchema(BaseModel):
    name: str
    current_balance: float = Field(ge=0)
    monthly_contribution: float = Field(ge=0)
    employer_match_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    employer_match_cap: float = Field(default=0.0, ge=0.0, le=1.0)

class InvestmentHoldingSchema(BaseModel):
    name: str
    value: float = Field(ge=0)
    category: str  # e.g., "EQUITIES", "FIXED_INCOME"
    ticker: Optional[str] = None
    is_employer_stock: bool = False

class FinancialHealthRequest(BaseModel):
    age: int = Field(gt=0, le=120)
    net_monthly_income: float = Field(ge=0)
    monthly_expenses: float = Field(ge=0)
    annual_gross_income: float = Field(ge=0)
    current_liquid_savings: float = Field(ge=0)
    job_stability: str = "STABLE"
    target_emergency_months: float = 6.0
    target_retirement_age: int = 67
    desired_annual_retirement_expenses: Optional[float] = None
    risk_tolerance: str = "MODERATE"
    num_dependents: int = 0
    consumer_debt: float = 0.0
    mortgage_balance: float = 0.0
    pre_tax_contributions: List[PreTaxContributionSchema] = []
    retirement_accounts: List[RetirementAccountSchema] = []
    investment_holdings: List[InvestmentHoldingSchema] = []

class HealthSummarySchema(BaseModel):
    composite_score: float
    grade: str
    primary_bottleneck: str
    sub_scores: Dict[str, float]

class FinancialHealthResponse(BaseModel):
    health_summary: HealthSummarySchema
    domain_analyses: Dict[str, Any]
