"""
Create (or reset) a realistic demo user and portfolio.

    python -m backend.app.scripts.seed

Safe to run repeatedly: the demo user is deleted and rebuilt each time. It only touches the
account with email demo@salarystrat.example, never real users.
"""
from datetime import date

from backend.app.configuration.database import session_scope
from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories import roth_ira_repository as iras
from backend.app.repositories import user_repository as users
from backend.app.services import income_service

DEMO_SUB = "demo-seed-user"
DEMO_EMAIL = "demo@salarystrat.example"


# NOTE on expenses: debt payments (including the mortgage) are entered under Debts and added on top of
# expenses by the engine adapter, so "housing" here is only property tax / HOA / maintenance.
def seed_demo(db) -> tuple[int, int]:
    """Build the demo data inside the given session. Returns (user_id, portfolio_id)."""
    old = users.get_user_by_email(db, DEMO_EMAIL)
    if old is not None:
        users.delete_user(db, old.id)
        db.expunge_all()      # the database cascaded the deletes; forget the stale objects

    user, _ = users.get_or_create_from_oidc(db, sub=DEMO_SUB, email=DEMO_EMAIL, name="Demo User")
    users.update_profile(db, user.id, age=32, state="TX", city="Houston")
    p = pr.create_portfolio(db, user.id, name="Demo Plan", employment_status="employed",
                            job_stability="high", risk_tolerance="moderate", dependents=1,
                            target_retirement_age=65)      # emergency target left on automatic
    income_service.save_household(
        db, user.id, p.id, household_type="single", other_monthly_income=200,
        earners=[income_service.EarnerInput(pay_text="7500 a month", annual_bonus=5000, take_home_monthly=5600)])
    pr.upsert_expenses(db, user.id, p.id, housing=650, transportation=450, food=650, utilities=220,
                       insurance=300, healthcare=150, education=0, entertainment=250,
                       subscriptions=60, other=200)
    pr.add_item(db, user.id, p.id, "cash_account", name="Checking", account_type="checking", balance=3500)
    pr.add_item(db, user.id, p.id, "cash_account", name="High-yield savings",
                account_type="high_yield_savings", balance=9000, interest_rate=0.042,
                monthly_contribution=300, purpose="emergency")
    pr.add_item(db, user.id, p.id, "debt", name="Visa", debt_type="credit_card", balance=4200,
                apr=0.2399, minimum_payment=120)
    pr.add_item(db, user.id, p.id, "debt", name="Car loan", debt_type="auto_loan", balance=11500,
                apr=0.065, minimum_payment=340, remaining_term_months=38)
    pr.add_item(db, user.id, p.id, "debt", name="Mortgage", debt_type="mortgage", balance=215000,
                apr=0.0425, minimum_payment=1450, remaining_term_months=300)
    k401 = pr.add_item(db, user.id, p.id, "investment_account", name="Employer 401(k)",
                       account_type="401K", balance=42000, monthly_contribution=450,
                       employer_match_rate=0.5, employer_match_cap=0.06,
                       allocation={"us_stocks": 0.7, "international_stocks": 0.2, "bonds": 0.1})
    pr.add_holding(db, user.id, k401.id, name="Total US Market Index", ticker="VTI", value=29400,
                   category="EQUITIES", is_diversified=True)
    pr.add_holding(db, user.id, k401.id, name="Employer stock", value=4200, category="EQUITIES",
                   is_employer_stock=True)
    pr.add_holding(db, user.id, k401.id, name="Bond index", ticker="BND", value=8400, category="FIXED_INCOME",
                   is_diversified=True)
    pr.add_item(db, user.id, p.id, "investment_account", name="Brokerage", account_type="TAXABLE",
                balance=6000, monthly_contribution=100)
    pr.add_item(db, user.id, p.id, "investment_account", name="Health Savings Account", account_type="HSA",
                balance=2800, monthly_contribution=150)
    pr.add_item(db, user.id, p.id, "pre_tax_contribution", name="401(k) deferral", monthly_amount=450,
                category="401k")
    pr.add_item(db, user.id, p.id, "pre_tax_contribution", name="HSA", monthly_amount=150, category="hsa")
    pr.add_item(db, user.id, p.id, "insurance_policy", name="Employer term life", insurance_type="life",
                coverage_amount=150000, premium=0, employer_provided=True)
    pr.add_item(db, user.id, p.id, "insurance_policy", name="Health PPO", insurance_type="health",
                coverage_amount=0, premium=300, deductible=2500)
    pr.add_item(db, user.id, p.id, "asset", name="Home", asset_type="real_estate", current_value=310000,
                associated_debt=215000)
    pr.add_item(db, user.id, p.id, "goal", name="Down payment on rental", target_amount=40000,
                current_amount=6000, target_date=date(2030, 6, 1), priority=2, category="housing")
    iras.create_ira(db, user.id, ira_type="roth", owner_birthdate=date(1994, 3, 14),
                    open_date=date(2018, 1, 2), contributions_balance=15000, earnings_balance=4200)
    return user.id, p.id


if __name__ == "__main__":
    from backend.app.configuration.config import require_real_database
    require_real_database()
    with session_scope() as session:
        uid, pid = seed_demo(session)
    print(f"Seeded demo user id={uid}, portfolio id={pid}")