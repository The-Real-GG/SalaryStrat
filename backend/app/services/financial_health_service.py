from sqlalchemy.orm import Session
from app.financial_engine.financial_health import calculate_financial_health
# from app.models import user, Debt, RetirementAccountModel, InvestmentHoldingModel  # Shrikar's DB models (he is/was supposed to make these)


def evaluate_user_financial_health_from_db(db: Session, user_id: int) -> dict:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ValueError(f"User {user_id} not found")

    profile_payload = {
        "age": user.age,
        "net_monthly_income": user.net_monthly_income,
        "monthly_expenses": user.monthly_expenses,
        "annual_gross_income": user.annual_gross_income,
        "current_liquid_savings": user.liquid_savings,
        "job_stability": user.job_stability,
        "target_emergency_months": user.target_emergency_months,
        "target_retirement_age": user.target_retirement_age,
        "desired_annual_retirement_expenses": user.desired_retirement_expenses,
        "risk_tolerance": user.risk_tolerance,
        "num_dependents": user.num_dependents,
        "consumer_debt": user.consumer_debt,
        "mortgage_balance": user.mortgage_balance,

        "pre_tax_contributions": [
            {"name": c.name, "amount": c.monthly_amount, "category": c.category}
            for c in user.pre_tax_contributions
        ],
        "retirement_accounts": [
            {
                "name": acc.name,
                "current_balance": acc.balance,
                "monthly_contribution": acc.monthly_contribution,
                "employer_match_rate": acc.match_rate,
                "employer_match_cap": acc.match_cap
            }
            for acc in user.retirement_accounts
        ],
        "investment_holdings": [
            {
                "name": h.name,
                "value": h.value,
                "category": h.category,
                "ticker": h.ticker,
                "is_employer_stock": h.is_employer_stock
            }
            for h.holdings
        ]
    }

    return calculate_financial_health(profile_payload)
