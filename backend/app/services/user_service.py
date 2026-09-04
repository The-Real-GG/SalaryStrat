from backend.app.models.user import User

class UserService:


    def register_user(self, user_data, db):
        user = User(
            user_id=user_data.user_id,
            name=user_data.name,
            email=user_data.email,
            password=user_data.password,
            salary = user_data.salary,
            age = user_data.age,
            gender = user_data.gender,
            phone = user_data.phone,
            address = user_data.address,
            city = user_data.city,
            state = user_data.state,
            zip_code = user_data.zip_code,


            )
        try:
            db.add(user)
            db.commit()
        except Exception as e:
            db.rollback()
            raise e
        return user
    
    
    