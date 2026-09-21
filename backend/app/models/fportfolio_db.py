from sqlalchemy import Column, Integer, String, DateTime, Double

from backend.app.configuration.database import Base
class FinancialPortfolio(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    monthly_salary = Column(Double)
    monthly_rent = Column(Double)
    monthly_utility_expense = Column(Double)
    
    name = Column(String(255))
    email = Column(String(255))
    password = Column(String(255))
    salary = Column(Integer)
    age = Column(Integer)
    gender = Column(String(255))
    phone = Column(String(255))
    address = Column(String(255))
    city = Column(String(255))
    state = Column(String(255))
    zip_code = Column(String(255))
    created_at = Column(DateTime)

    #Work on this over the weekend