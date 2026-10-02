from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.configuration.dependencies import get_db
from backend.app.schemas.user import UserRegister, UserLogin
from backend.app.services.user_service import UserService
from backend.app.models.user import User


router = APIRouter()

service = UserService()


@router.post("/register")
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    print("Router Reached")

    return service.register_user(
        user_data=user_data,
        db=db
    )


@router.post("/login")
def login_user(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    print("Login Router Reached")

    user = (
        db.query(User)
        .filter(User.email == user_data.email)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if user.password != user_data.password:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    return {
        "message": "Login successful",
        "user": {
            "user_id": user.user_id,
            "name": user.name,
            "email": user.email,
            "age": user.age,
            "gender": user.gender,
            "phone": user.phone,
            "address": user.address,
            "city": user.city,
            "state": user.state,
            "zip_code": user.zip_code,
            "salary": user.salary,
        }
    }