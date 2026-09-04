from pydantic import BaseModel

class UserRegister(BaseModel):
    user_id: int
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


