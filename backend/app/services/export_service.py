"""A person's own data, as a plain dictionary, so they can download a copy (privacy / portability)."""
import datetime

from sqlalchemy.orm import Session

from backend.app.repositories import analysis_repository as analysis
from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories import roth_ira_repository as iras
from backend.app.repositories import user_repository as users

USER_FIELDS = ("email", "name", "age", "city", "state", "created_at")


def _row(obj, skip=("id", "portfolio_id", "user_id", "investment_account_id")) -> dict:
    out = {}
    for column in obj.__table__.columns:
        if column.name in skip:
            continue
        value = getattr(obj, column.name)
        out[column.name] = value.isoformat() if isinstance(value, (datetime.date, datetime.datetime)) else value
    return out


def export_user_data(db: Session, user_id: int) -> dict:
    user = users.get_user(db, user_id)
    plans = []
    for p in pr.list_portfolios(db, user_id):
        full = pr.load_full_portfolio(db, user_id, p.id)
        plan = _row(full)
        plan.update(
            income=_row(full.income) if full.income else None,
            income_earners=[_row(x) for x in full.earners],
            expense_items=[_row(x) for x in full.expense_items],
            expenses=_row(full.expenses) if full.expenses else None,
            cash_accounts=[_row(x) for x in full.cash_accounts],
            debts=[_row(x) for x in full.debts],
            investment_accounts=[{**_row(a), "holdings": [_row(h) for h in a.holdings]} for a in full.investment_accounts],
            pre_tax_contributions=[_row(x) for x in full.pre_tax_contributions],
            insurance_policies=[_row(x) for x in full.insurance_policies],
            assets=[_row(x) for x in full.assets],
            goals=[_row(x) for x in full.goals],
            recent_scores=[{"date": s.created_at.isoformat(), "score": s.composite_score, "grade": s.grade}
                           for s in analysis.list_snapshots(db, user_id, p.id, limit=20)],
        )
        plans.append(plan)
    return {
        "exported_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "profile": {k: (getattr(user, k).isoformat() if isinstance(getattr(user, k), datetime.datetime) else getattr(user, k))
                    for k in USER_FIELDS},
        "plans": plans,
        "iras": [_row(i) for i in iras.list_iras(db, user_id)],
    }