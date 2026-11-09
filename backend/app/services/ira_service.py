"""
IRA tracking built on the RothIRA class (classes/roth_ira.py) and persisted in the database.

Fixes over the standalone class:
  * contributions are saved, and year-to-date totals reset automatically each January;
  * the annual limit is enforced across ALL of a person's IRAs combined (as the IRS does);
  * Traditional IRAs are supported (their withdrawals are taxable income).
Income-based eligibility limits for Roth contributions are NOT modelled.
"""
import datetime

from sqlalchemy.orm import Session

from backend.app.classes.roth_ira import RothIRA
from backend.app.repositories import roth_ira_repository as repo
from backend.app.repositories.errors import ValidationError


def _to_class(row, today: datetime.date) -> RothIRA:
    ira = RothIRA(owner_birthdate=row.owner_birthdate, open_date=row.open_date)
    ira.contributions_balance = float(row.contributions_balance or 0)
    ira.earnings_balance = float(row.earnings_balance or 0)
    ira.ytd_contributions = _ytd_this_year(row, today)
    return ira


def _ytd_this_year(row, today: datetime.date) -> float:
    return float(row.ytd_contributions or 0) if row.ytd_year == today.year else 0.0


def ira_status(row, today: datetime.date | None = None) -> dict:
    """Everything the UI shows for one IRA."""
    today = today or datetime.date.today()
    ira = _to_class(row, today)
    return {
        "id": row.id, "ira_type": row.ira_type,
        "owner_age": round(ira.owner_age, 1),
        "annual_limit": ira.current_max_allowed_contribution,
        "ytd_contributions": ira.ytd_contributions,
        "remaining_this_year": max(0.0, ira.current_max_allowed_contribution - ira.ytd_contributions),
        "five_year_rule_met": ira.is_five_year_rule_met,
        "contributions_balance": ira.contributions_balance,
        "earnings_balance": ira.earnings_balance,
        "total_balance": ira.total_balance,
    }


def record_contribution(db: Session, user_id: int, ira_id: int, amount: float,
                        today: datetime.date | None = None) -> str:
    """Save a contribution if it fits under the annual limit across all the user's IRAs."""
    today = today or datetime.date.today()
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount != amount or amount <= 0:
        raise ValidationError("Enter a contribution greater than zero.")
    row = repo.get_ira(db, user_id, ira_id)
    ira = _to_class(row, today)
    all_ytd = sum(_ytd_this_year(r, today) for r in repo.list_iras(db, user_id))
    limit = ira.current_max_allowed_contribution
    if all_ytd + amount > limit:
        left = max(0.0, limit - all_ytd)
        raise ValidationError(f"Exceeds the annual IRA limit of ${limit:,.0f} across all your IRAs "
                              f"(${left:,.2f} left this year).")
    repo.set_contribution_totals(db, user_id, ira_id,
                                 contributions_balance=ira.contributions_balance + amount,
                                 ytd_contributions=_ytd_this_year(row, today) + amount, ytd_year=today.year)
    return f"Recorded a ${amount:,.2f} contribution."


def simulate_withdrawal(row, amount: float, today: datetime.date | None = None) -> dict:
    """What-if only: nothing is saved."""
    today = today or datetime.date.today()
    if amount is None or amount <= 0:
        raise ValidationError("Enter a withdrawal greater than zero.")
    total = float(row.contributions_balance or 0) + float(row.earnings_balance or 0)
    if amount > total:
        raise ValidationError(f"You only have ${total:,.2f} in this account.")
    ira = _to_class(row, today)
    if row.ira_type == "traditional":
        before_59_half = ira.owner_age < 59.5
        return {"status": "Taxable income" + (" + 10% early-withdrawal penalty" if before_59_half else ""),
                "amount": amount, "source": "Pre-tax balance (all of it is taxable)"}
    return ira.withdraw(amount)
