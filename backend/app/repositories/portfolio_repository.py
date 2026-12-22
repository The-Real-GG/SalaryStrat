"""
Portfolio persistence.

SECURITY RULE: every function takes the signed-in `user_id` (from st.user via the user
repository, NEVER from a form field) and only ever touches rows that belong to that user.
A row owned by someone else behaves exactly like a row that doesn't exist.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.app.models.portfolio import (Asset, CashAccount, Debt, ExpenseItem, Expenses, Goal, Income,
                                          IncomeEarner, InsurancePolicy, InvestmentAccount, InvestmentHolding,
                                          Portfolio, PreTaxContribution)
from backend.app.repositories.errors import NotFoundError, ValidationError
from backend.app.repositories.validation import clean_fields

MAX_PORTFOLIOS_PER_USER = 10
MAX_ITEMS_PER_PORTFOLIO = 200

# Public names for the "many" tables hanging off a portfolio.
ITEM_MODELS = {
    "cash_account": CashAccount,
    "debt": Debt,
    "investment_account": InvestmentAccount,
    "pre_tax_contribution": PreTaxContribution,
    "insurance_policy": InsurancePolicy,
    "expense_item": ExpenseItem,
    "asset": Asset,
    "goal": Goal,
}


# --------------------------------------------------------------------------- portfolios
def get_portfolio(db: Session, user_id: int, portfolio_id: int) -> Portfolio:
    p = db.scalar(select(Portfolio).where(Portfolio.id == portfolio_id, Portfolio.user_id == user_id))
    if p is None:
        raise NotFoundError("Portfolio not found.")
    return p


def list_portfolios(db: Session, user_id: int) -> list[Portfolio]:
    return list(db.scalars(select(Portfolio).where(Portfolio.user_id == user_id, Portfolio.is_active)
                           .order_by(Portfolio.created_at, Portfolio.id)))


def create_portfolio(db: Session, user_id: int, /, **fields) -> Portfolio:
    if len(list_portfolios(db, user_id)) >= MAX_PORTFOLIOS_PER_USER:
        raise ValidationError(f"You can keep at most {MAX_PORTFOLIOS_PER_USER} portfolios.")
    cleaned = clean_fields(Portfolio, fields)
    p = Portfolio(user_id=user_id, **cleaned)
    p.income = Income()
    p.expenses = Expenses()
    db.add(p)
    db.flush()
    return p


def get_or_create_default_portfolio(db: Session, user_id: int) -> Portfolio:
    existing = list_portfolios(db, user_id)
    return existing[0] if existing else create_portfolio(db, user_id)


def update_portfolio(db: Session, user_id: int, portfolio_id: int, /, **fields) -> Portfolio:
    p = get_portfolio(db, user_id, portfolio_id)
    for key, value in clean_fields(Portfolio, fields).items():
        setattr(p, key, value)
    db.flush()
    return p


def delete_portfolio(db: Session, user_id: int, portfolio_id: int) -> None:
    db.delete(get_portfolio(db, user_id, portfolio_id))
    db.flush()


def load_full_portfolio(db: Session, user_id: int, portfolio_id: int) -> Portfolio:
    """Portfolio with every child collection loaded in a few queries (used by the engine adapter)."""
    p = db.scalar(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == user_id)
        .options(selectinload(Portfolio.income), selectinload(Portfolio.earners), selectinload(Portfolio.expenses),
                 selectinload(Portfolio.expense_items), selectinload(Portfolio.tax_profile),
                 selectinload(Portfolio.cash_accounts), selectinload(Portfolio.debts),
                 selectinload(Portfolio.investment_accounts).selectinload(InvestmentAccount.holdings),
                 selectinload(Portfolio.pre_tax_contributions), selectinload(Portfolio.insurance_policies),
                 selectinload(Portfolio.assets), selectinload(Portfolio.goals),
                 selectinload(Portfolio.user))
        .execution_options(populate_existing=True))      # always reflect the database, never a stale cache
    if p is None:
        raise NotFoundError("Portfolio not found.")
    return p


# ------------------------------------------------------------- income / expenses (1-to-1)
def _upsert_one(db: Session, user_id: int, portfolio_id: int, model, fields: dict):
    get_portfolio(db, user_id, portfolio_id)                   # ownership check
    cleaned = clean_fields(model, fields)
    row = db.get(model, portfolio_id)
    if row is None:
        row = model(portfolio_id=portfolio_id, **cleaned)
        db.add(row)
    else:
        for key, value in cleaned.items():
            setattr(row, key, value)
    db.flush()
    return row


def upsert_income(db: Session, user_id: int, portfolio_id: int, /, **fields) -> Income:
    return _upsert_one(db, user_id, portfolio_id, Income, fields)


def upsert_tax_profile(db: Session, user_id: int, portfolio_id: int, /, **fields):
    from backend.app.models.portfolio import TaxProfile
    return _upsert_one(db, user_id, portfolio_id, TaxProfile, fields)


def get_kelly_assumptions(db: Session, user_id: int, portfolio_id: int):
    from backend.app.models.portfolio import KellyAssumptions
    get_portfolio(db, user_id, portfolio_id)                   # ownership check
    return db.get(KellyAssumptions, portfolio_id)


def upsert_kelly_assumptions(db: Session, user_id: int, portfolio_id: int, /, **fields):
    from backend.app.models.portfolio import KellyAssumptions
    return _upsert_one(db, user_id, portfolio_id, KellyAssumptions, fields)


def delete_kelly_assumptions(db: Session, user_id: int, portfolio_id: int) -> None:
    row = get_kelly_assumptions(db, user_id, portfolio_id)
    if row is not None:
        db.delete(row)
        db.flush()


# ------------------------------------------------------------------------------ earners
MAX_EARNERS = 2


def list_earners(db: Session, user_id: int, portfolio_id: int) -> list[IncomeEarner]:
    get_portfolio(db, user_id, portfolio_id)
    return list(db.scalars(select(IncomeEarner).where(IncomeEarner.portfolio_id == portfolio_id)
                           .order_by(IncomeEarner.position)))


def upsert_earner(db: Session, user_id: int, portfolio_id: int, position: int, /, **fields) -> IncomeEarner:
    """Create or update the earner at `position` (1 = plan owner, 2 = partner)."""
    if isinstance(position, bool) or position not in range(1, MAX_EARNERS + 1):
        raise ValidationError(f"An earner's position must be 1 or {MAX_EARNERS}.")
    get_portfolio(db, user_id, portfolio_id)
    cleaned = clean_fields(IncomeEarner, fields)
    row = db.scalar(select(IncomeEarner).where(IncomeEarner.portfolio_id == portfolio_id,
                                               IncomeEarner.position == position))
    if row is None:
        row = IncomeEarner(portfolio_id=portfolio_id, position=position, **cleaned)
        db.add(row)
    else:
        for key, value in cleaned.items():
            setattr(row, key, value)
    db.flush()
    return row


def delete_earner(db: Session, user_id: int, portfolio_id: int, position: int) -> bool:
    get_portfolio(db, user_id, portfolio_id)
    row = db.scalar(select(IncomeEarner).where(IncomeEarner.portfolio_id == portfolio_id,
                                               IncomeEarner.position == position))
    if row is None:
        return False
    db.delete(row)
    db.flush()
    return True


def upsert_expenses(db: Session, user_id: int, portfolio_id: int, /, **fields) -> Expenses:
    return _upsert_one(db, user_id, portfolio_id, Expenses, fields)


# ------------------------------------------------------------ item collections (1-to-many)
def _model_for(kind: str):
    try:
        return ITEM_MODELS[kind]
    except KeyError:
        raise ValidationError(f"Unknown item type '{kind}'. Valid: {', '.join(sorted(ITEM_MODELS))}.")


def list_items(db: Session, user_id: int, portfolio_id: int, kind: str) -> list:
    model = _model_for(kind)
    get_portfolio(db, user_id, portfolio_id)
    return list(db.scalars(select(model).where(model.portfolio_id == portfolio_id).order_by(model.id)))


def add_item(db: Session, user_id: int, portfolio_id: int, kind: str, /, **fields):
    model = _model_for(kind)
    get_portfolio(db, user_id, portfolio_id)
    if len(list_items(db, user_id, portfolio_id, kind)) >= MAX_ITEMS_PER_PORTFOLIO:
        raise ValidationError(f"Too many {kind} entries (max {MAX_ITEMS_PER_PORTFOLIO}).")
    row = model(portfolio_id=portfolio_id, **clean_fields(model, fields, partial=False))
    db.add(row)
    db.flush()
    return row


def _owned_item(db: Session, user_id: int, kind: str, item_id: int):
    model = _model_for(kind)
    row = db.scalar(select(model).join(Portfolio, Portfolio.id == model.portfolio_id)
                    .where(model.id == item_id, Portfolio.user_id == user_id))
    if row is None:
        raise NotFoundError(f"{kind.replace('_', ' ').capitalize()} not found.")
    return row


def get_item(db: Session, user_id: int, kind: str, item_id: int):
    return _owned_item(db, user_id, kind, item_id)


def update_item(db: Session, user_id: int, kind: str, item_id: int, /, **fields):
    row = _owned_item(db, user_id, kind, item_id)
    for key, value in clean_fields(_model_for(kind), fields).items():
        setattr(row, key, value)
    db.flush()
    return row


def delete_item(db: Session, user_id: int, kind: str, item_id: int) -> None:
    row = _owned_item(db, user_id, kind, item_id)
    parent = row.portfolio
    db.delete(row)
    db.flush()
    db.expire(parent)          # drop the parent's cached child list so it can't hold the deleted row


# ------------------------------------------------------------- holdings (inside an investment account)
def _owned_account(db: Session, user_id: int, account_id: int) -> InvestmentAccount:
    return _owned_item(db, user_id, "investment_account", account_id)


def _owned_holding(db: Session, user_id: int, holding_id: int) -> InvestmentHolding:
    row = db.scalar(select(InvestmentHolding)
                    .join(InvestmentAccount, InvestmentAccount.id == InvestmentHolding.investment_account_id)
                    .join(Portfolio, Portfolio.id == InvestmentAccount.portfolio_id)
                    .where(InvestmentHolding.id == holding_id, Portfolio.user_id == user_id))
    if row is None:
        raise NotFoundError("Holding not found.")
    return row


def list_holdings(db: Session, user_id: int, account_id: int) -> list[InvestmentHolding]:
    _owned_account(db, user_id, account_id)
    return list(db.scalars(select(InvestmentHolding)
                           .where(InvestmentHolding.investment_account_id == account_id)
                           .order_by(InvestmentHolding.id)))


def add_holding(db: Session, user_id: int, account_id: int, /, **fields) -> InvestmentHolding:
    _owned_account(db, user_id, account_id)
    row = InvestmentHolding(investment_account_id=account_id,
                            **clean_fields(InvestmentHolding, fields, partial=False))
    db.add(row)
    db.flush()
    return row


def update_holding(db: Session, user_id: int, holding_id: int, /, **fields) -> InvestmentHolding:
    row = _owned_holding(db, user_id, holding_id)
    for key, value in clean_fields(InvestmentHolding, fields).items():
        setattr(row, key, value)
    db.flush()
    return row


def delete_holding(db: Session, user_id: int, holding_id: int) -> None:
    row = _owned_holding(db, user_id, holding_id)
    parent = row.account
    db.delete(row)
    db.flush()
    db.expire(parent)

def get_forecast_assumptions(db: Session, user_id: int, portfolio_id: int):
    from backend.app.models.portfolio import ForecastAssumptions
    get_portfolio(db, user_id, portfolio_id)                   # ownership check
    return db.get(ForecastAssumptions, portfolio_id)


def upsert_forecast_assumptions(db: Session, user_id: int, portfolio_id: int, /, **fields):
    from backend.app.models.portfolio import ForecastAssumptions
    return _upsert_one(db, user_id, portfolio_id, ForecastAssumptions, fields)


def delete_forecast_assumptions(db: Session, user_id: int, portfolio_id: int) -> None:
    row = get_forecast_assumptions(db, user_id, portfolio_id)
    if row is not None:
        db.delete(row)
        db.flush()
