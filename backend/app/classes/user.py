from urllib import response

import requests


class User:
    def __init__(self, user_id, email, password, age, gender, salary, name, phone, address, city, state, zip_code, financial_portfolio):
        self.email = email
        self.user_id = user_id
        self.password = password
        self.age = age
        self.gender = gender
        self.salary = salary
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
            "salary": self.salary,
            "age": self.age,
            "gender": self.gender,


            "phone": self.phone,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "zip_code": self.zip_code

        }

        try:
            response = requests.post("http://127.0.0.1:8000/users/register", json=data, timeout=5)
            print (response.status_code)
            print (response.text)
            print (response.json())

        except Exception as e:
            print("Request Failed", e)

            
    def set_name(self, new_name):
        self.name = new_name
        print("setting name to: " + self.name)
        data = {

        }

    def set_phone(self, new_phone):
        self.phone = new_phone

    def set_salary(self, new_salary):
        self.salary = new_salary

    def set_age(self, new_age):
        self.age = new_age

    def set_gender(self, new_gender):
        self.gender = new_gender

    def set_city(self, new_city):
        self.city = new_city

    def set_state(self, new_state):
        self.state = new_state

    def set_zip_code(self, new_zip_code):
        self.zip_code = new_zip_code

    def get_salary(self):
        return self.salary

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






