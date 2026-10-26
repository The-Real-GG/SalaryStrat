from sqlalchemy import Column, Integer, String, DateTime, Double

from backend.app.configuration.database import Base
class FinancialPortfolio(Base):
    __tablename__ = "portfolio"
    id = Column(Integer, primary_key=True)
    employment_status = Column(String)
    risk_tolerance = Column(String)
    gross_monthly_income = Column(Double)
    net_monthly_income = Column(Double)
    housing_expenses = Column(Double)
    food_expenses = Column(Double)
    transportation_expenses = Column(Double)
    utilities_expense = Column(Double)
    salary = Column(Double)
    monthly_emergency_savings_allocation = Column(Double)

    #Work on this over the weekend