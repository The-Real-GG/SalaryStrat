from sqlalchemy import Column, Integer, String

from backend.app.configuration.database import Base

class User(Base):
    __tablename__ = "users"
    user_id = Column(Integer, primary_key=True)
    name = Column(String)
    email = Column(String)
    password = Column(String)
    salary = Column(Integer)
    age = Column(Integer)
    gender = Column(String)
    phone = Column(String)
    address = Column(String)
    city = Column(String)
    state = Column(String)
    zip_code = Column(String)

#work on user

