from pydantic import BaseModel

class UserRegister(BaseModel):
    user_id: str
    name: str
    email: str
    password: str
    salary: int
    age: int
    gender: str
    phone: str
    address: str
    city: str
    state: str
    zip_code: str


