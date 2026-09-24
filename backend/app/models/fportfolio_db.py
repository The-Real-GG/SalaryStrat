from sqlalchemy import Column, Integer, String, DateTime, Double

from backend.app.configuration.database import Base
class FinancialPortfolio(Base):
    __tablename__ = "portfolio"
    id = Column(Integer, primary_key=True)
    monthly_salary = Column(Double)
    monthly_rent = Column(Double)
    monthly_utility_expense = Column(Double)
    net_monthly_income = Column(Double)
    current_liquid_savings = Column(Double)
    monthly_expenses = Column(Double)
    essential_monthly_expenses = Column(Double)
    job_stability = Column(String)
    taxable_investments = Column(Double)
    monthly_emergency_savings_allocation = Column(Double)

    #Work on this over the weekend