import streamlit as st
import datetime

from pyarrow import null

from backend.app.classes.user import User
from backend.app.utils.api_client import register_user_api, login_user_api, update_user_api

# Import local data classes if needed for client-side calculations/validation
from backend.app.classes.financial_portfolio import FinancialPortfolio, PersonalInformation, IncomeInformation, ExpenseInformation, CashAccount, DebtItem
from backend.app.classes.roth_ira import RothIRA

st.set_page_config(page_title="Financial Advisor Portal", page_icon="C:\\Users\\k1710821\\OneDrive - Katy Independent School District\\My Pictures\\Screenshots\\Screenshot 2026-10-19 093558.png", layout="wide")
loggedIn = False
# Initialize session state for logged-in user tracking
if "logged_in_user" not in st.session_state:
    st.session_state["logged_in_user"] = None
st.sidebar.title("Navigation")
app_mode = st.sidebar.selectbox("Choose a Section", ["Home / Login", "Register User", "Portfolio Overview", "Roth IRA Calculator"])

#Login
if app_mode == "Home / Login":
    st.title("User Login & Session")
    
    if st.session_state["logged_in_user"] is None:
        with st.form("login_form"):
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            submit_login = st.form_submit_button("Login")
            
        if submit_login:
            res = login_user_api(email, password)
            if isinstance(res, dict) and "error" in res:
                st.error(f"Connection failed: {res['error']}")
            elif res.status_code == 200:
                data = res.json()
                st.session_state["logged_in_user"] = data.get("user")
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Invalid email or password.")
    else:
        user = st.session_state["logged_in_user"]
        st.success(f"Welcome back, {user.get('name')}!")
        loggedIn = True
        st.write("### Profile Information")
        st.json(user)
        loggedIn = True
        
        if st.button("Logout"):
            st.session_state["logged_in_user"] = None
            st.rerun()
            loggedIn = False



#Registering a new user
elif app_mode == "Register User":
    st.title("Register New User")
    
    with st.form("register_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Full Name")
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            age = st.number_input("Age", min_value=1, max_value=120, value=30)
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        with col2:
            phone = st.text_input("Phone Number")
            address = st.text_input("Address")
            city = st.text_input("City")
            state = st.text_input("State")
            zip_code = st.text_input("Zip Code")

        submitted = st.form_submit_button("Register")
        
        if submitted:
            payload = {
                "name": name,
                "email": email,
                "password": password,
                "age": age,
                "gender": gender,
                "phone": phone,
                "address": address,
                "city": city,
                "state": state,
                "zip_code": zip_code,
            }
            res = register_user_api(payload)
            if isinstance(res, dict) and "error" in res:
                st.error(f"Error connecting to backend: {res['error']}")
            elif res.status_code == 200:
                st.success("User registered successfully in the database[cite: 6]!")
            else:
                st.error(f"Registration failed: {res.text}")

#Analyzing portfolio using Financial Portfolio Class.
elif app_mode == "Portfolio Overview":
    st.title("Financial Portfolio Dashboard")
    st.write("Configure your parameters below to evaluate metrics using your backend models.")
    # if st.session_state["logged_in_user"] is not None:


    col1, col2 = st.columns(2)
    with col1:
        age_input = st.number_input("Age", value=4)
        employment = st.selectbox("Employment Status", ["employed", "self-employed", "unemployed"])
        risk = st.selectbox("Risk Tolerance", ["conservative", "moderate", "aggressive"])
        gross_inc = st.number_input("Gross Monthly Income", value=7000.0)
        net_inc = st.number_input("Net Monthly Income", value=5500.0)
    with col2:
        housing_exp = st.number_input("Housing Expense", value=1800.0)
        food_exp = st.number_input("Food Expense", value=600.0)
        transport_exp = st.number_input("Transportation Expense", value=500.0)
        utilities_exp = st.number_input("Utilities Expense", value=250.0)
        salary = st.number_input("Salary", value=10000.0)
    if st.button("Calculate Portfolio Metrics"):
        # Construct portfolio using data class structures from backend
        try:
            portfolio = FinancialPortfolio(
                personal=PersonalInformation(age=age_input, employment_status=employment, risk_tolerance=risk),
                income=IncomeInformation(gross_monthly_income=gross_inc, net_monthly_income=net_inc),
                expenses=ExpenseInformation(housing=housing_exp, food=food_exp, transportation=transport_exp, utilities=utilities_exp),
                cash_accounts=[CashAccount(name="Savings", account_type="savings", balance=10000, purpose="emergency_fund")],
                debts=[DebtItem(name="Credit Card", debt_type="credit_card", balance=2000, apr=0.18, minimum_payment=100)]
            )
            portfolio.validate()
            summary = portfolio.summary()
            
            st.success("Portfolio successfully analyzed!")
            st.json(summary)
        except ValueError as ve:
            st.error(f"Validation Error: {ve}")

#Basic RothIRA Calculator (NEEDS FXING SINCE IRA CAN BE NON ROTH)
elif app_mode == "Roth IRA Calculator":
    st.title("Roth IRA Simulator")
    st.write("Test contributions and projected limits based on your `roth_ira.py` backend logic[cite: 2].")

    birthdate = st.date_input("Owner Birthdate", value=datetime.date(1995, 5, 12))
    open_date = st.date_input("Account Open Date", value=datetime.date(2020, 1, 1))
    
    ira = RothIRA(owner_birthdate=birthdate, open_date=open_date)
    
    st.metric(label="Current Owner Age", value=f"{ira.owner_age:.1f} years")
    st.metric(label="Max Allowed YTD Contribution", value=f"${ira.current_max_allowed_contribution:,.2f}")
    st.write(f"Five-Year Rule Met: **{ira.is_five_year_rule_met}**")

    contribution_amount = st.number_input("Contribute Amount ($)", min_value=0.0, value=1000.0, step=100.0)
    if st.button("Simulate Contribution"):
        result_message = ira.contribute(contribution_amount)
        st.info(result_message)
        st.write(f"Updated Contributions Balance: **${ira.contributions_balance:,.2f}**")