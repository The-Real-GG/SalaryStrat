"""
Input validation shared by all repositories.

Every write goes through `clean_fields`, which:
  * rejects fields the caller isn't allowed to set (blocks mass-assignment of ids/ownership),
  * coerces and range-checks values using the column definitions themselves,
  * checks enumerated values against the lists in models/types.py.
"""
import math
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, Integer, JSON, Numeric, String

from backend.app.models import types as T
from backend.app.repositories.errors import ValidationError

# Columns nobody may set through the repositories (identity, ownership, timestamps).
PROTECTED = {"id", "user_id", "portfolio_id", "investment_account_id", "position", "created_at", "updated_at",
             "last_login_at", "auth_provider", "auth_sub", "ytd_year"}

# (table, column) -> allowed values
ENUMS = {
    ("portfolios", "employment_status"): T.EMPLOYMENT_STATUSES,
    ("portfolios", "risk_tolerance"): T.RISK_LEVELS,
    ("portfolios", "job_stability"): T.JOB_STABILITY,
    ("debts", "debt_type"): T.DEBT_TYPES,
    ("cash_accounts", "account_type"): T.CASH_ACCOUNT_TYPES,
    ("investment_accounts", "account_type"): T.INVESTMENT_ACCOUNT_TYPES,
    ("investment_holdings", "category"): T.HOLDING_CATEGORIES,
    ("insurance_policies", "insurance_type"): T.INSURANCE_TYPES,
    ("insurance_policies", "premium_frequency"): T.PREMIUM_FREQUENCIES,
    ("roth_ira_accounts", "ira_type"): T.IRA_TYPES,
    ("income_earners", "pay_basis"): T.PAY_BASES,
    ("income", "household_type"): T.HOUSEHOLD_TYPES,
    ("expense_items", "category"): T.EXPENSE_CATEGORIES,
    ("expense_items", "bucket"): T.BUDGET_BUCKETS,
    ("expense_items", "kind"): T.EXPENSE_KINDS,
    ("expense_items", "frequency"): T.EXPENSE_FREQUENCIES,
    ("tax_profiles", "hsa_coverage"): T.HSA_COVERAGES,
    ("resource_links", "category"): T.LINK_CATEGORIES,
}

# (table, column) -> (min, max) inclusive. Mirrors / tightens the database CHECK constraints.
RANGES = {
    ("goals", "priority"): (1, 5),
    ("portfolios", "dependents"): (0, 30),
    ("portfolios", "target_retirement_age"): (30, 100),
    ("portfolios", "target_emergency_months"): (0, 60),
    ("debts", "apr"): (0, 5),                    # fractions: 5 = 500%
    ("cash_accounts", "interest_rate"): (0, 1),
    ("investment_accounts", "employer_match_rate"): (0, 5),
    ("investment_accounts", "employer_match_cap"): (0, 1),
    ("debts", "remaining_term_months"): (0, 1200),
    ("income_earners", "hours_per_week"): (1, 100),
    ("income_earners", "weeks_per_year"): (1, 52),
    ("expenses", "target_needs_pct"): (0, 1),
    ("expenses", "target_wants_pct"): (0, 1),
    ("expenses", "target_savings_pct"): (0, 1),
    ("tax_profiles", "state_tax_rate"): (0, 0.2),
    ("tax_profiles", "match_cap_1"): (0, 1),
    ("tax_profiles", "match_cap_2"): (0, 1),
    ("tax_profiles", "match_rate_1"): (0, 5),
    ("tax_profiles", "match_rate_2"): (0, 5),
    ("tax_profiles", "age_1"): (14, 120),
    ("tax_profiles", "age_2"): (14, 120),
    ("tax_profiles", "tax_year"): (2000, 2100),
    ("kelly_assumptions", "equity_return"): (0, 0.5),
    ("kelly_assumptions", "equity_volatility"): (0.02, 1),
    ("kelly_assumptions", "risk_free_rate"): (0, 0.2),
}

# Upper-case enum values are normalised so "401k" and "401K" both work.
UPPERCASE_ENUMS = {("investment_accounts", "account_type"), ("investment_holdings", "category")}


def _check_range(table: str, name: str, value) -> None:
    bounds = RANGES.get((table, name))
    if bounds and not bounds[0] <= value <= bounds[1]:
        raise ValidationError(f"{name} must be between {bounds[0]} and {bounds[1]}.")


def _coerce(table: str, col, value):
    name = col.name
    if value is None:
        if col.nullable:
            return None
        raise ValidationError(f"{name} is required.")
    t = col.type

    if isinstance(t, Boolean):
        if not isinstance(value, bool):
            raise ValidationError(f"{name} must be true or false.")
        return value

    if isinstance(t, Numeric):
        if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
            raise ValidationError(f"{name} must be a number.")
        num = float(value)
        if not math.isfinite(num):
            raise ValidationError(f"{name} must be a finite number.")
        if num < 0:
            raise ValidationError(f"{name} cannot be negative.")
        if num >= 10 ** (t.precision - t.scale):
            raise ValidationError(f"{name} is too large.")
        _check_range(table, name, num)
        return round(num, t.scale)

    if isinstance(t, Integer):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValidationError(f"{name} must be a whole number.")
        if float(value) != int(value):
            raise ValidationError(f"{name} must be a whole number.")
        if int(value) < 0:
            raise ValidationError(f"{name} cannot be negative.")
        _check_range(table, name, int(value))
        return int(value)

    if isinstance(t, Date):
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            raise ValidationError(f"{name} must be a valid date (YYYY-MM-DD).")

    if isinstance(t, JSON):
        if not isinstance(value, (dict, list)):
            raise ValidationError(f"{name} must be a dictionary or list.")
        return value

    if isinstance(t, String):
        if not isinstance(value, str):
            raise ValidationError(f"{name} must be text.")
        text = value.strip()
        if name == "name" and not text:
            raise ValidationError("Name cannot be empty.")
        if t.length and len(text) > t.length:
            raise ValidationError(f"{name} is too long (max {t.length} characters).")
        allowed = ENUMS.get((table, name))
        if allowed is not None:
            if (table, name) in UPPERCASE_ENUMS:
                text = text.upper()
            else:
                text = text.lower()
            if text not in allowed:
                raise ValidationError(f"{name} must be one of: {', '.join(sorted(allowed))}.")
        return text or None if col.nullable else text

    return value


def clean_fields(model, data: dict, *, only: set | None = None, partial: bool = True) -> dict:
    """
    Validate `data` for `model`. `only` restricts to an explicit allow-list (used for user
    profiles). With partial=False, columns without a default must be supplied.
    """
    table = model.__table__
    columns = {c.name: c for c in table.columns if c.name not in PROTECTED and not c.primary_key}
    unknown = set(data) - set(columns)
    if unknown:
        raise ValidationError(f"Unknown or protected field(s): {', '.join(sorted(unknown))}.")
    if only is not None:
        blocked = set(data) - only
        if blocked:
            raise ValidationError(f"Field(s) not editable: {', '.join(sorted(blocked))}.")
    cleaned = {k: _coerce(table.name, columns[k], v) for k, v in data.items()}

    if not partial:
        missing = [n for n, c in columns.items()
                   if n not in cleaned and not c.nullable and c.default is None and c.server_default is None]
        if missing:
            raise ValidationError(f"Missing required field(s): {', '.join(missing)}.")

    alloc = cleaned.get("allocation")
    if alloc:
        if not isinstance(alloc, dict) or any(
                isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 for v in alloc.values()):
            raise ValidationError("allocation must map names to non-negative numbers.")
        if abs(sum(alloc.values()) - 1.0) > 0.001:
            raise ValidationError("Investment allocation must add up to 100%.")
    return cleaned