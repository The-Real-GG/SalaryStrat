from pydantic import BaseModel, Field, EmailStr
from typing import Any, Optional


class UserLogin(BaseModel):
    email: str
    password: str

class UserRegister(BaseModel):
    user_id: Optional[int] = None  # Optional since backend generates it automatically
    name: str
    email: str
    password: str
    age: int
    gender: str
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    salary: Optional[float] = 0.0

class UserUpdate(BaseModel):
    name: str
    email: EmailStr
    age: int
    gender: str
    phone: str | None
    address: str | None
    city: str | None
    state: str | None
    zip_code: str | None
    financial_portfolio: dict[str, Any]
