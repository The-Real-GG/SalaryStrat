from sqlalchemy import func
from backend.app.models.user import User

class UserService:

    def register_user(self, user_data, db):
        # Query the maximum (last) user_id currently in the database
        max_id = db.query(func.max(User.user_id)).scalar()
        
        # If the table is empty, start at 1; otherwise, take max_id + 1
        next_user_id = (max_id + 1) if max_id is not None else 1

        user = User(
            user_id=next_user_id,  # Automatically assigned
            name=user_data.name,
            email=user_data.email,
            password=user_data.password,
            age=user_data.age,
            gender=user_data.gender,
            phone=user_data.phone,
            address=user_data.address,
            city=user_data.city,
            state=user_data.state,
            zip_code=user_data.zip_code,
        )
        try:
            db.add(user)
            db.commit()
            db.refresh(user)
        except Exception as e:
            db.rollback()
            raise e
        return user