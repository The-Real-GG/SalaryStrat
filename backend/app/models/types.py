"""Shared column types and allowed-value lists for the data layer."""
from sqlalchemy import Numeric

# Stored as exact NUMERIC in the database; returned to Python as float, matching the
# float-based dataclasses in classes/financial_portfolio.py and the financial engine.
Money = Numeric(14, 2, asdecimal=False)   # dollars
Rate = Numeric(7, 4, asdecimal=False)     # fractions, e.g. 0.2399 = 23.99% APR (engine convention)

# Allowed values. Stored as plain strings (so adding a value never needs a migration)
# and validated in the repository layer. Values mirror what the financial engine expects.
from backend.app.models import choices as C

EMPLOYMENT_STATUSES = C.values(C.EMPLOYMENT_CHOICES)
RISK_LEVELS = C.values(C.RISK_CHOICES)
JOB_STABILITY = C.values(C.STABILITY_CHOICES)
DEBT_TYPES = C.values(C.DEBT_CHOICES)
CASH_ACCOUNT_TYPES = C.values(C.CASH_ACCOUNT_CHOICES)
# Engine convention (retirement_analysis.RetirementAccount): uppercase.
INVESTMENT_ACCOUNT_TYPES = C.values(C.INVESTMENT_ACCOUNT_CHOICES)
RETIREMENT_ACCOUNT_TYPES = C.RETIREMENT_ACCOUNT_TYPES
TAX_ADVANTAGED_TYPES = RETIREMENT_ACCOUNT_TYPES | {"HSA", "529"}
HOLDING_CATEGORIES = C.values(C.HOLDING_CHOICES)   # engine convention
INSURANCE_TYPES = C.values(C.INSURANCE_CHOICES)
PREMIUM_FREQUENCIES = C.values(C.PREMIUM_FREQUENCY_CHOICES)
IRA_TYPES = {"roth", "traditional"}
AUTH_PROVIDERS = {"google"}
from backend.app.services import salary as _salary   # noqa: E402  (single source of truth for pay bases)

PAY_BASES = set(_salary.BASES)
HOUSEHOLD_TYPES = C.values(C.HOUSEHOLD_CHOICES)
EXPENSE_CATEGORIES = C.values(C.EXPENSE_CATEGORY_CHOICES)
BUDGET_BUCKETS = C.values(C.BUDGET_BUCKET_CHOICES)
EXPENSE_KINDS = C.values(C.EXPENSE_KIND_CHOICES)
EXPENSE_FREQUENCIES = C.values(C.EXPENSE_FREQUENCY_CHOICES)
HSA_COVERAGES = C.values(C.HSA_COVERAGE_CHOICES)
LINK_CATEGORIES = C.values(C.LINK_CATEGORY_CHOICES)
SCORE_METHODS = C.values(C.SCORE_METHOD_CHOICES)
