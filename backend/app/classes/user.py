from urllib import response
import requests


class User:
    def __init__(self, user_id, email, password, age, gender, name, phone, address, city, state, zip_code, financial_portfolio):
        self.email = email
        self.user_id = user_id
        self.password = password
        self.age = age
        self.gender = gender
        self.name = name
        self.phone = phone
        self.address = address
        self.city = city
        self.state = state
        self.zip_code = zip_code
        self.financial_portfolio = financial_portfolio

    def register_user(self):
        print("register user: " + self.name)
        data = {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "password": self.password,
            "age": self.age,
            "gender": self.gender,
            "phone": self.phone,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "zip_code": self.zip_code,
            "financial_portfolio": self.financial_portfolio
        }

        try:
            response = requests.post("http://127.0.0.1:8000/users/register", json=data, timeout=5)
            print(response.status_code)
            print(response.text)
            print(response.json())
        except Exception as e:
            print("Request Failed", e)

    def update_user(self):
        print(f"updating user in database: {self.user_id}")
        data = {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "password": self.password,
            "age": self.age,
            "gender": self.gender,
            "phone": self.phone,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "zip_code": self.zip_code,
            "financial_portfolio": self.financial_portfolio
        }

        try:
            # Assuming a RESTful endpoint structure like /users/{user_id} for updates
            response = requests.put(f"http://127.0.0.1:8000/users/{self.user_id}", json=data, timeout=5)
            print(response.status_code)
            print(response.text)
            return response
        except Exception as e:
            print("Update Failed", e)
            return None

    def set_name(self, new_name):
        self.name = new_name
        print("setting name to: " + self.name)
        self.update_user()

    def set_phone(self, new_phone):
        self.phone = new_phone
        print("setting phone to: " + str(self.phone))
        self.update_user()

    def set_age(self, new_age):
        self.age = new_age
        print("setting age to: " + str(self.age))
        self.update_user()

    def set_gender(self, new_gender):
        self.gender = new_gender
        print("setting gender to: " + str(self.gender))
        self.update_user()

    def set_city(self, new_city):
        self.city = new_city
        print("setting city to: " + str(self.city))
        self.update_user()

    def set_state(self, new_state):
        self.state = new_state
        print("setting state to: " + str(self.state))
        self.update_user()

    def set_zip_code(self, new_zip_code):
        self.zip_code = new_zip_code
        print("setting zip code to: " + str(self.zip_code))
        self.update_user()

    def get_age(self):
        return self.age

    def get_gender(self):
        return self.gender

    def get_city(self):
        return self.city

    def get_state(self):
        return self.state

    def get_zip_code(self):
        return self.zip_code