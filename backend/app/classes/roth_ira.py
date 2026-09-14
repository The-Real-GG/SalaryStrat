import datetime

class RothIRA:


    def __init__(self, owner_birthdate: datetime.date, open_date: datetime.date):
        self.contributions_balance: float = 0.0
        
        self.earnings_balance: float = 0.0

        self.owner_birthdate: datetime.date = owner_birthdate


        self.account_open_date: datetime.date = open_date

        self.ytd_contributions: float = 0.0
        self.base_limit: float = 7500.0
        self.catch_up_allowance: float = 1100.0


    @property
    def total_balance(self) -> float:
        return self.contributions_balance + self.earnings_balance


    @property
    def owner_age(self) -> float:
        today = datetime.date.today()
        return (today - self.owner_birthdate).days / 365.25


    @property
    def current_max_allowed_contribution(self) -> float:
        if self.owner_age >= 50.0:
            return self.base_limit + self.catch_up_allowance
        return self.base_limit


    @property
    def is_five_year_rule_met(self) -> bool:
        today = datetime.date.today()
        return (today - self.account_open_date).days >= (5 * 365.25)


    def contribute(self, amount: float) -> str:
        if self.ytd_contributions + amount > self.current_max_allowed_contribution:
            return "Transaction Denied: Exceeds annual IRS contribution limits."

        self.contributions_balance += amount
        self.ytd_contributions += amount
        return f"Successfully contributed ${amount:,.2f}."


    def withdraw(self, amount: float) -> dict:
        if amount <= self.contributions_balance:
            self.contributions_balance -= amount
            return {"status": "Tax-Free & Penalty-Free", "amount": amount, "source": "Principal"}

        excess = amount - self.contributions_balance
        if self.owner_age >= 59.5 and self.is_five_year_rule_met:
            status = "Qualified Distribution (Tax-Free & Penalty-Free)"
        else:
            status = "Non-Qualified Distribution (Subject to Income Tax & 10% Penalty)"

        return {"status": status, "amount": amount, "source": "Mixed/Earnings"}