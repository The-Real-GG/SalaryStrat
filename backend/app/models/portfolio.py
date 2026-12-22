"""
Portfolio and everything that hangs off it. Field names mirror the dataclasses in
classes/financial_portfolio.py and the engine's input dataclasses so the Step 3 adapter
is a straight mapping.
"""
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.configuration.database import Base
from backend.app.models.types import Money, Rate
from backend.app.models.user import utcnow

CASCADE = {"cascade": "all, delete-orphan", "passive_deletes": True}


def _fk(target: str):
    return ForeignKey(target, ondelete="CASCADE")


class Portfolio(Base):
    __tablename__ = "portfolios"
    __table_args__ = (
        CheckConstraint("dependents >= 0", name="dependents_nonneg"),
        CheckConstraint("job_stability IN ('low','medium','high')", name="job_stability_valid"),
        CheckConstraint("risk_tolerance IN ('conservative','moderate','aggressive')", name="risk_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(_fk("users.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, default="My Plan")
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    employment_status: Mapped[str] = mapped_column(String(32), nullable=False, default="employed")
    job_stability: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    risk_tolerance: Mapped[str] = mapped_column(String(16), nullable=False, default="moderate")
    dependents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    target_retirement_age: Mapped[int] = mapped_column(Integer, nullable=False, default=67)
    # NULL = automatic: the engine picks the recommended reserve for the user's income stability.
    target_emergency_months: Mapped[float | None] = mapped_column(Rate, nullable=True, default=None)
    desired_annual_retirement_expenses: Mapped[float | None] = mapped_column(Money)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow,
                                                 onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="portfolios")
    income = relationship("Income", uselist=False, back_populates="portfolio", **CASCADE)
    earners = relationship("IncomeEarner", back_populates="portfolio", order_by="IncomeEarner.position", **CASCADE)
    expenses = relationship("Expenses", uselist=False, back_populates="portfolio", **CASCADE)
    tax_profile = relationship("TaxProfile", uselist=False, back_populates="portfolio", **CASCADE)
    kelly_assumptions = relationship("KellyAssumptions", uselist=False, back_populates="portfolio", **CASCADE)
    forecast_assumptions = relationship("ForecastAssumptions", uselist=False, back_populates="portfolio", **CASCADE)
    expense_items = relationship("ExpenseItem", back_populates="portfolio", order_by="ExpenseItem.id", **CASCADE)
    cash_accounts = relationship("CashAccount", back_populates="portfolio", **CASCADE)
    debts = relationship("Debt", back_populates="portfolio", **CASCADE)
    investment_accounts = relationship("InvestmentAccount", back_populates="portfolio", **CASCADE)
    pre_tax_contributions = relationship("PreTaxContribution", back_populates="portfolio", **CASCADE)
    insurance_policies = relationship("InsurancePolicy", back_populates="portfolio", **CASCADE)
    assets = relationship("Asset", back_populates="portfolio", **CASCADE)
    goals = relationship("Goal", back_populates="portfolio", **CASCADE)
    analysis_snapshots = relationship("AnalysisSnapshot", back_populates="portfolio",
                                      order_by="AnalysisSnapshot.created_at.desc()", **CASCADE)


class Income(Base):
    """Household income totals. This is what the financial engine reads.

    Since Step 6 these totals are DERIVED from the household's `IncomeEarner` rows (see
    services/income_service.py) and rewritten every time the earners change; `other_monthly_income`
    is the one household-level figure entered directly. For data saved before Step 6, the totals are
    all there is, and the service builds the first earner from them on demand.
    """
    __tablename__ = "income"
    __table_args__ = (
        CheckConstraint("gross_monthly_income >= 0 AND net_monthly_income >= 0 "
                        "AND other_monthly_income >= 0 AND annual_bonus >= 0", name="nonneg"),
        CheckConstraint("household_type IN ('single','dual')", name="household_type_valid"),
    )
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), primary_key=True)
    gross_monthly_income: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    net_monthly_income: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    other_monthly_income: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    annual_bonus: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    household_type: Mapped[str] = mapped_column(String(8), nullable=False, default="single", server_default="single")
    portfolio = relationship("Portfolio", back_populates="income")


class IncomeEarner(Base):
    """One person's job. Position 1 is the plan owner, position 2 is an optional partner."""
    __tablename__ = "income_earners"
    __table_args__ = (
        UniqueConstraint("portfolio_id", "position", name="uq_income_earners_portfolio_position"),
        CheckConstraint("position IN (1,2)", name="position_valid"),
        CheckConstraint("pay_amount >= 0 AND annual_bonus >= 0 AND (take_home_monthly IS NULL OR take_home_monthly >= 0)",
                        name="nonneg"),
        CheckConstraint("pay_basis IN ('year','month','semimonthly','biweekly','week','hour')", name="pay_basis_valid"),
        CheckConstraint("hours_per_week > 0 AND hours_per_week <= 100 AND weeks_per_year > 0 AND weeks_per_year <= 52",
                        name="schedule_valid"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), nullable=False, index=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    label: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    pay_amount: Mapped[float] = mapped_column(Money, nullable=False, default=0)       # per `pay_basis`
    pay_basis: Mapped[str] = mapped_column(String(16), nullable=False, default="year")
    hours_per_week: Mapped[float] = mapped_column(Rate, nullable=False, default=40, server_default="40")
    weeks_per_year: Mapped[float] = mapped_column(Rate, nullable=False, default=52, server_default="52")
    annual_bonus: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    # NULL = "estimate it for me" (until Step 8 adds real tax tables); a number is the person's real take-home.
    take_home_monthly: Mapped[float | None] = mapped_column(Money, nullable=True)
    portfolio = relationship("Portfolio", back_populates="earners")


class Expenses(Base):
    __tablename__ = "expenses"
    __table_args__ = (
        CheckConstraint("housing >= 0 AND transportation >= 0 AND food >= 0 AND utilities >= 0 "
                        "AND insurance >= 0 AND healthcare >= 0 AND education >= 0 "
                        "AND entertainment >= 0 AND subscriptions >= 0 AND other >= 0", name="nonneg"),
        CheckConstraint("target_needs_pct >= 0 AND target_wants_pct >= 0 AND target_savings_pct >= 0 "
                        "AND ABS(target_needs_pct + target_wants_pct + target_savings_pct - 1) < 0.0005",
                        name="targets_valid"),
    )
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), primary_key=True)
    housing: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    transportation: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    food: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    utilities: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    insurance: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    healthcare: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    education: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    entertainment: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    subscriptions: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    other: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    essential_monthly: Mapped[float | None] = mapped_column(Money)   # optional override
    # Budget split targets (Step 7): shares of take-home pay. Must add up to 1.
    target_needs_pct: Mapped[float] = mapped_column(Rate, nullable=False, default=0.50, server_default="0.5")
    target_wants_pct: Mapped[float] = mapped_column(Rate, nullable=False, default=0.30, server_default="0.3")
    target_savings_pct: Mapped[float] = mapped_column(Rate, nullable=False, default=0.20, server_default="0.2")
    portfolio = relationship("Portfolio", back_populates="expenses")


class ExpenseItem(Base):
    """One line of the budget. The ten category totals on `Expenses` are DERIVED from these rows
    (services/budget_service.recompute_expense_totals) so the engine adapter keeps working unchanged."""
    __tablename__ = "expense_items"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="nonneg"),
        CheckConstraint("bucket IN ('need','want')", name="bucket_valid"),
        CheckConstraint("kind IN ('fixed','flexible')", name="kind_valid"),
        CheckConstraint("frequency IN ('weekly','biweekly','monthly','quarterly','semiannual','annual')",
                        name="frequency_valid"),
        CheckConstraint("category IN ('housing','transportation','food','utilities','insurance','healthcare',"
                        "'education','entertainment','subscriptions','other')", name="category_valid"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="other")
    bucket: Mapped[str] = mapped_column(String(8), nullable=False, default="need")
    kind: Mapped[str] = mapped_column(String(10), nullable=False, default="fixed")
    amount: Mapped[float] = mapped_column(Money, nullable=False, default=0)           # per `frequency`
    frequency: Mapped[str] = mapped_column(String(12), nullable=False, default="monthly")
    portfolio = relationship("Portfolio", back_populates="expense_items")


class CashAccount(Base):
    __tablename__ = "cash_accounts"
    __table_args__ = (CheckConstraint("balance >= 0 AND interest_rate >= 0 AND monthly_contribution >= 0",
                                      name="nonneg"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    account_type: Mapped[str] = mapped_column(String(32), nullable=False, default="savings")
    balance: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    interest_rate: Mapped[float] = mapped_column(Rate, nullable=False, default=0)
    monthly_contribution: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    purpose: Mapped[str] = mapped_column(String(64), nullable=False, default="general")
    portfolio = relationship("Portfolio", back_populates="cash_accounts")


class Debt(Base):
    __tablename__ = "debts"
    __table_args__ = (CheckConstraint("balance >= 0 AND apr >= 0 AND minimum_payment >= 0", name="nonneg"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    debt_type: Mapped[str] = mapped_column(String(32), nullable=False, default="other")
    balance: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    apr: Mapped[float] = mapped_column(Rate, nullable=False, default=0)          # fraction, 0.2399
    minimum_payment: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    remaining_term_months: Mapped[int | None] = mapped_column(Integer)
    is_variable_rate: Mapped[bool] = mapped_column(default=False, nullable=False)
    portfolio = relationship("Portfolio", back_populates="debts")


class InvestmentAccount(Base):
    __tablename__ = "investment_accounts"
    __table_args__ = (CheckConstraint("balance >= 0 AND monthly_contribution >= 0 "
                                      "AND employer_match_rate >= 0 AND employer_match_cap >= 0",
                                      name="nonneg"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    account_type: Mapped[str] = mapped_column(String(32), nullable=False, default="TAXABLE")
    balance: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    monthly_contribution: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    employer_match_rate: Mapped[float] = mapped_column(Rate, nullable=False, default=0)  # 0.50 = 50% match
    employer_match_cap: Mapped[float] = mapped_column(Rate, nullable=False, default=0)    # 0.06 = up to 6% of salary
    allocation: Mapped[dict | None] = mapped_column(JSON)    # {"us_stocks": 0.6, "bonds": 0.4}
    portfolio = relationship("Portfolio", back_populates="investment_accounts")
    holdings = relationship("InvestmentHolding", back_populates="account", **CASCADE)


class InvestmentHolding(Base):
    __tablename__ = "investment_holdings"
    __table_args__ = (CheckConstraint("value >= 0", name="nonneg"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    investment_account_id: Mapped[int] = mapped_column(_fk("investment_accounts.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    ticker: Mapped[str | None] = mapped_column(String(16))
    value: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    category: Mapped[str] = mapped_column(String(16), nullable=False, default="EQUITIES")
    is_employer_stock: Mapped[bool] = mapped_column(default=False, nullable=False)
    # True for index funds / ETFs / mutual funds; False for individual stocks (used for concentration risk).
    is_diversified: Mapped[bool] = mapped_column(default=False, nullable=False, server_default=false())
    account = relationship("InvestmentAccount", back_populates="holdings")


class PreTaxContribution(Base):
    __tablename__ = "pre_tax_contributions"
    __table_args__ = (CheckConstraint("monthly_amount >= 0", name="nonneg"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    monthly_amount: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="general")
    portfolio = relationship("Portfolio", back_populates="pre_tax_contributions")


class InsurancePolicy(Base):
    __tablename__ = "insurance_policies"
    __table_args__ = (CheckConstraint("coverage_amount >= 0 AND premium >= 0 AND deductible >= 0",
                                      name="nonneg"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    insurance_type: Mapped[str] = mapped_column(String(32), nullable=False, default="other")
    coverage_amount: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    premium: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    premium_frequency: Mapped[str] = mapped_column(String(16), nullable=False, default="monthly")
    deductible: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    employer_provided: Mapped[bool] = mapped_column(default=False, nullable=False)
    portfolio = relationship("Portfolio", back_populates="insurance_policies")


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (CheckConstraint("current_value >= 0 AND associated_debt >= 0", name="nonneg"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(32), nullable=False, default="other")
    current_value: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    associated_debt: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    portfolio = relationship("Portfolio", back_populates="assets")


class Goal(Base):
    __tablename__ = "goals"
    __table_args__ = (CheckConstraint("target_amount >= 0 AND current_amount >= 0", name="nonneg"),
                      CheckConstraint("priority BETWEEN 1 AND 5", name="priority_range"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    target_amount: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    current_amount: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    target_date: Mapped[date | None] = mapped_column(Date)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="general")
    portfolio = relationship("Portfolio", back_populates="goals")

class KellyAssumptions(Base):
    """Optional overrides for the Kelly suggestion (Step 10). One row per plan; NULL = use the sourced default."""
    __tablename__ = "kelly_assumptions"
    __table_args__ = (
        CheckConstraint("equity_return IS NULL OR (equity_return >= 0 AND equity_return <= 0.5)", name="return_valid"),
        CheckConstraint("equity_volatility IS NULL OR (equity_volatility >= 0.02 AND equity_volatility <= 1)", name="vol_valid"),
        CheckConstraint("risk_free_rate IS NULL OR (risk_free_rate >= 0 AND risk_free_rate <= 0.2)", name="rf_valid"),
    )
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), primary_key=True)
    equity_return: Mapped[float | None] = mapped_column(Rate)
    equity_volatility: Mapped[float | None] = mapped_column(Rate)
    risk_free_rate: Mapped[float | None] = mapped_column(Rate)
    portfolio = relationship("Portfolio", back_populates="kelly_assumptions")


class ForecastAssumptions(Base):
    """The person's own settings for the net-worth forecast (Step 12). One row per plan; NULL = use the plan or the sourced default."""
    __tablename__ = "forecast_assumptions"
    __table_args__ = (
        CheckConstraint("stock_return IS NULL OR (stock_return >= 0 AND stock_return <= 0.3)", name="stock_return_valid"),
        CheckConstraint("stock_volatility IS NULL OR (stock_volatility >= 0 AND stock_volatility <= 0.8)", name="stock_vol_valid"),
        CheckConstraint("bond_return IS NULL OR (bond_return >= 0 AND bond_return <= 0.2)", name="bond_return_valid"),
        CheckConstraint("bond_volatility IS NULL OR (bond_volatility >= 0 AND bond_volatility <= 0.5)", name="bond_vol_valid"),
        CheckConstraint("stock_bond_correlation IS NULL OR (stock_bond_correlation >= -1 AND stock_bond_correlation <= 1)", name="corr_valid"),
        CheckConstraint("inflation IS NULL OR (inflation >= 0 AND inflation <= 0.15)", name="inflation_valid"),
        CheckConstraint("cash_rate IS NULL OR (cash_rate >= 0 AND cash_rate <= 0.2)", name="cash_rate_valid"),
        CheckConstraint("equity_share IS NULL OR (equity_share >= 0 AND equity_share <= 1)", name="equity_share_valid"),
        CheckConstraint("monthly_contribution IS NULL OR monthly_contribution >= 0", name="contribution_nonneg"),
        CheckConstraint("other_retirement_income IS NULL OR other_retirement_income >= 0", name="other_income_nonneg"),
        CheckConstraint("retirement_age IS NULL OR (retirement_age >= 0 AND retirement_age <= 110)", name="retirement_age_valid"),
        CheckConstraint("end_age IS NULL OR (end_age >= 1 AND end_age <= 110)", name="end_age_valid"),
        CheckConstraint("method IS NULL OR method IN ('parametric','history')", name="method_valid"),
    )
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), primary_key=True)
    stock_return: Mapped[float | None] = mapped_column(Rate)
    stock_volatility: Mapped[float | None] = mapped_column(Rate)
    bond_return: Mapped[float | None] = mapped_column(Rate)
    bond_volatility: Mapped[float | None] = mapped_column(Rate)
    stock_bond_correlation: Mapped[float | None] = mapped_column(Rate)
    inflation: Mapped[float | None] = mapped_column(Rate)
    cash_rate: Mapped[float | None] = mapped_column(Rate)
    equity_share: Mapped[float | None] = mapped_column(Rate)
    monthly_contribution: Mapped[float | None] = mapped_column(Money)
    other_retirement_income: Mapped[float | None] = mapped_column(Money)
    retirement_age: Mapped[int | None] = mapped_column(Integer)
    end_age: Mapped[int | None] = mapped_column(Integer)
    method: Mapped[str | None] = mapped_column(String(16))
    redirect_debt_payments: Mapped[bool | None] = mapped_column(Boolean)
    portfolio = relationship("Portfolio", back_populates="forecast_assumptions")


class TaxProfile(Base):
    """Inputs the savings cascade needs that aren't stored elsewhere (Step 8). One row per plan.
    Per-earner columns end in _1 (plan owner) or _2 (partner). NULL means "work it out from the rest of the plan"
    (for example the match from the Investments tab), so nothing has to be typed twice."""
    __tablename__ = "tax_profiles"
    __table_args__ = (
        CheckConstraint("hsa_coverage IN ('none','self','family')", name="hsa_coverage_valid"),
        CheckConstraint("state_tax_rate >= 0 AND state_tax_rate <= 0.2", name="state_rate_valid"),
        CheckConstraint("(age_1 IS NULL OR (age_1 >= 14 AND age_1 <= 120)) AND (age_2 IS NULL OR (age_2 >= 14 AND age_2 <= 120))",
                        name="ages_valid"),
        CheckConstraint("(match_rate_1 IS NULL OR match_rate_1 >= 0) AND (match_rate_2 IS NULL OR match_rate_2 >= 0) "
                        "AND (match_cap_1 IS NULL OR (match_cap_1 >= 0 AND match_cap_1 <= 1)) "
                        "AND (match_cap_2 IS NULL OR (match_cap_2 >= 0 AND match_cap_2 <= 1)) "
                        "AND (deferral_1 IS NULL OR deferral_1 >= 0) AND (deferral_2 IS NULL OR deferral_2 >= 0)",
                        name="plan_inputs_nonneg"),
        CheckConstraint("tax_year IS NULL OR (tax_year >= 2000 AND tax_year <= 2100)", name="tax_year_valid"),
    )
    portfolio_id: Mapped[int] = mapped_column(_fk("portfolios.id"), primary_key=True)
    tax_year: Mapped[int | None] = mapped_column(Integer)                 # NULL = current year
    state_tax_rate: Mapped[float] = mapped_column(Rate, nullable=False, default=0, server_default="0")
    hsa_coverage: Mapped[str] = mapped_column(String(8), nullable=False, default="none", server_default="none")
    age_1: Mapped[int | None] = mapped_column(Integer)
    age_2: Mapped[int | None] = mapped_column(Integer)
    has_plan_1: Mapped[bool | None] = mapped_column()
    has_plan_2: Mapped[bool | None] = mapped_column()
    match_rate_1: Mapped[float | None] = mapped_column(Rate)
    match_rate_2: Mapped[float | None] = mapped_column(Rate)
    match_cap_1: Mapped[float | None] = mapped_column(Rate)
    match_cap_2: Mapped[float | None] = mapped_column(Rate)
    deferral_1: Mapped[float | None] = mapped_column(Money)               # monthly 401(k) contribution now
    deferral_2: Mapped[float | None] = mapped_column(Money)
    portfolio = relationship("Portfolio", back_populates="tax_profile")


class ResourceLink(Base):
    """A personal bookmark: the user names and saves a link to one of their own account sites (Step 8).
    Belongs to the USER, not a plan, so it survives plan deletion. The app stores the address and opens it in a
    new tab; it never fetches it."""
    __tablename__ = "resource_links"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(_fk("users.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    category: Mapped[str] = mapped_column(String(16), nullable=False, default="other", server_default="other")
    notes: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
