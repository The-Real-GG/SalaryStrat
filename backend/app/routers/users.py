from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session
from backend.app.configuration.dependencies import get_db
from backend.app.schemas.user import UserRegister
from backend.app.services.user_service import UserService
router = APIRouter()
service = UserService()
#cool
@router.post("/register")
def register_user(user_data: UserRegister, db: Session = Depends(get_db)):
    print("Router Reached")
    return service.register_user(user_data=user_data, db=db)