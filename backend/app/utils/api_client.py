import requests

BASE_URL = "http://127.0.0.1:8000"

def register_user_api(payload: dict):
    try:
        response = requests.post(f"{BASE_URL}/users/register", json=payload, timeout=5)
        return response
    except Exception as e:
        return {"error": str(e)}

def login_user_api(email: str, password: str):
    try:
        response = requests.post(f"{BASE_URL}/users/login", json={"email": email, "password": password}, timeout=5)
        return response
    except Exception as e:
        return {"error": str(e)}

def update_user_api(user_id: int, payload: dict):
    try:
        response = requests.put(f"{BASE_URL}/users/{user_id}", json=payload, timeout=5)
        return response
    except Exception as e:
        return {"error": str(e)}