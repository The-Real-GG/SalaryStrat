"""Shared column types and allowed-value lists for the data layer."""
from sqlalchemy import Numeric

# Stored as exact NUMERIC in the database; returned to Python as float, matching the
# float-based dataclasses in classes/financial_portfolio.py and the financial engine.
Money = Numeric(14, 2, asdecimal=False)   # dollars
Rate = Numeric(7, 4, asdecimal=False)     # fractions, e.g. 0.2399 = 23.99% APR (engine convention)

# Allowed values. Stored as plain strings (so adding a value never needs a migration)
# and validated in the repository layer. Values mirror what the financial engine expects.
EMPLOYMENT_STATUSES = {"employed", "self_employed", "unemployed", "student", "retired", "other"}
RISK_LEVELS = {"conservative", "moderate", "aggressive"}
JOB_STABILITY = {"low", "medium", "high"}
DEBT_TYPES = {"mortgage", "student_loan", "auto_loan", "credit_card", "personal_loan", "medical", "other"}
CASH_ACCOUNT_TYPES = {"checking", "savings", "high_yield_savings", "money_market", "cd", "other"}
# Engine convention (retirement_analysis.RetirementAccount): uppercase.
INVESTMENT_ACCOUNT_TYPES = {"401K", "ROTH_401K", "ROTH_IRA", "TRADITIONAL_IRA", "HSA", "TAXABLE", "OTHER"}
TAX_ADVANTAGED_TYPES = {"401K", "ROTH_401K", "ROTH_IRA", "TRADITIONAL_IRA", "HSA"}
HOLDING_CATEGORIES = {"EQUITIES", "FIXED_INCOME", "CASH", "OTHER"}   # engine convention
INSURANCE_TYPES = {"life", "disability", "health", "auto", "home", "renters", "umbrella", "other"}
PREMIUM_FREQUENCIES = {"monthly", "quarterly", "semiannual", "annual"}
IRA_TYPES = {"roth", "traditional"}
AUTH_PROVIDERS = {"google"}
