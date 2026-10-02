from pydantic import BaseModel



class UserLogin(BaseModel):
    email: str
    password: str

class UserRegister(BaseModel):
    user_id: int
    name: str
    email: str
    password: str
    age: int
    gender: str
    phone: str
    address: str
    city: str
    state: str
    zip_code: str


