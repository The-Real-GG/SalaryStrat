from backend.app.classes.user import User
from sqlalchemy.orm import Session
returning = input("Have you previously used a salary strat (Y/N)")
if returning == "Y":
    user = input("Enter your username: ")
    password = input("Enter your password: ")

if returning == "N":

    name  = input("Enter your username: ")
    password = input("Enter your password: ")
    salary = input("Enter your salary: ")
    salary = int(salary)
    email = input("Enter your email address: ")
    age = input("Enter your age: ")
    age = int(age)
    gender = input("Enter your gender: ")
    phone = input("Enter your phone number: ")
    address = input("Enter your address: ")
    city = input("Enter your city: ")
    state = input("Enter your state: ")
    zipcode = input("Enter your zipcode: ")
    user = User(1, name = name, email = email, password = password, salary = salary, age = age, gender = gender, phone = phone, address = address, city = city, state = state, zip_code = zipcode)
    user.register_user()

