from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional


@dataclass
class PersonalInformation:
    age: int
    employment_status: str
    dependents: int = 0
    risk_tolerance: str = "moderate"

    def validate(self) -> None:
        if self.age < 0:
            raise ValueError("Age cannot be negative.")

        if self.dependents < 0:
            raise ValueError("Dependents cannot be negative.")

        valid_risk_levels = {
            "conservative",
            "moderate",
            "aggressive",
        }

        if self.risk_tolerance not in valid_risk_levels:
            raise ValueError(
                f"Risk tolerance must be one of: "
                f"{', '.join(valid_risk_levels)}"
            )


@dataclass
class IncomeInformation:
    gross_monthly_income: float
    net_monthly_income: float
    other_monthly_income: float = 0.0

    @property
    def total_monthly_income(self) -> float:
        return (
            self.net_monthly_income
            + self.other_monthly_income
        )

    def validate(self) -> None:
        if self.gross_monthly_income < 0:
            raise ValueError("Gross income cannot be negative.")

        if self.net_monthly_income < 0:
            raise ValueError("Net income cannot be negative.")

        if self.other_monthly_income < 0:
            raise ValueError("Other income cannot be negative.")



@dataclass
class ExpenseInformation:
    housing: float = 0.0
    transportation: float = 0.0
    food: float = 0.0
    utilities: float = 0.0
    insurance: float = 0.0
    healthcare: float = 0.0
    education: float = 0.0
    entertainment: float = 0.0
    subscriptions: float = 0.0
    other: float = 0.0

    @property
    def total_monthly_expenses(self) -> float:
        return sum([
            self.housing,
            self.transportation,
            self.food,
            self.utilities,
            self.insurance,
            self.healthcare,
            self.education,
            self.entertainment,
            self.subscriptions,
            self.other,
        ])

    def validate(self) -> None:
        expenses = {
            "housing": self.housing,
            "transportation": self.transportation,
            "food": self.food,
            "utilities": self.utilities,
            "insurance": self.insurance,
            "healthcare": self.healthcare,
            "education": self.education,
            "entertainment": self.entertainment,
            "subscriptions": self.subscriptions,
            "other": self.other,
        }

        for name, value in expenses.items():
            if value < 0:
                raise ValueError(
                    f"{name} expense cannot be negative."
                )


@dataclass
class CashAccount:
    name: str
    account_type: str
    balance: float
    interest_rate: float = 0.0
    monthly_contribution: float = 0.0
    purpose: str = "general"

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError("Cash account name cannot be empty.")

        if self.balance < 0:
            raise ValueError("Cash balance cannot be negative.")

        if self.interest_rate < 0:
            raise ValueError("Interest rate cannot be negative.")

        if self.monthly_contribution < 0:
            raise ValueError(
                "Monthly contribution cannot be negative."
            )



@dataclass
class DebtItem:
    name: str
    debt_type: str
    balance: float
    apr: float
    minimum_payment: float
    remaining_term_months: Optional[int] = None
    is_variable_rate: bool = False

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError("Debt name cannot be empty.")

        if self.balance < 0:
            raise ValueError("Debt balance cannot be negative.")

        if self.apr < 0:
            raise ValueError("APR cannot be negative.")

        if self.minimum_payment < 0:
            raise ValueError(
                "Minimum payment cannot be negative."
            )

        if (
            self.remaining_term_months is not None
            and self.remaining_term_months < 0
        ):
            raise ValueError(
                "Remaining term cannot be negative."
            )



@dataclass
class InvestmentAccount:
    name: str
    account_type: str
    balance: float
    monthly_contribution: float = 0.0
    employer_match: float = 0.0

    # Portfolio allocation represented as percentages.
    # Example:
    # {
    #     "us_stocks": 0.60,
    #     "international_stocks": 0.20,
    #     "bonds": 0.15,
    #     "cash": 0.05
    # }
    allocation: dict[str, float] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError(
                "Investment account name cannot be empty."
            )

        if self.balance < 0:
            raise ValueError(
                "Investment balance cannot be negative."
            )

        if self.monthly_contribution < 0:
            raise ValueError(
                "Monthly contribution cannot be negative."
            )

        if self.employer_match < 0:
            raise ValueError(
                "Employer match cannot be negative."
            )

        # If an allocation was provided, make sure it adds to 100%.
        if self.allocation:
            for asset, percentage in self.allocation.items():
                if percentage < 0:
                    raise ValueError(
                        f"Allocation for {asset} cannot be negative."
                    )

            total_allocation = sum(self.allocation.values())

            if abs(total_allocation - 1.0) > 0.001:
                raise ValueError(
                    "Investment allocation must add up to 100%."
                )



@dataclass
class InsurancePolicy:
    name: str
    insurance_type: str
    coverage_amount: float
    premium: float
    premium_frequency: str = "monthly"
    deductible: float = 0.0
    employer_provided: bool = False

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError(
                "Insurance policy name cannot be empty."
            )

        if self.coverage_amount < 0:
            raise ValueError(
                "Coverage amount cannot be negative."
            )

        if self.premium < 0:
            raise ValueError(
                "Insurance premium cannot be negative."
            )

        if self.deductible < 0:
            raise ValueError(
                "Deductible cannot be negative."
            )



@dataclass
class Asset:
    name: str
    asset_type: str
    current_value: float
    associated_debt: float = 0.0

    @property
    def equity(self) -> float:
        return self.current_value - self.associated_debt

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError("Asset name cannot be empty.")

        if self.current_value < 0:
            raise ValueError(
                "Asset value cannot be negative."
            )

        if self.associated_debt < 0:
            raise ValueError(
                "Associated debt cannot be negative."
            )



@dataclass
class FinancialGoal:
    name: str
    target_amount: float
    current_amount: float
    target_date: date
    priority: int = 3
    category: str = "general"

    @property
    def remaining_amount(self) -> float:
        return max(
            self.target_amount - self.current_amount,
            0.0,
        )

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError("Goal name cannot be empty.")

        if self.target_amount < 0:
            raise ValueError(
                "Target amount cannot be negative."
            )

        if self.current_amount < 0:
            raise ValueError(
                "Current amount cannot be negative."
            )

        if not 1 <= self.priority <= 5:
            raise ValueError(
                "Goal priority must be between 1 and 5."
            )



@dataclass
class FinancialPortfolio:

 
    personal: PersonalInformation
    income: IncomeInformation
    expenses: ExpenseInformation

  
    cash_accounts: List[CashAccount] = field(
        default_factory=list
    )

    debts: List[DebtItem] = field(
        default_factory=list
    )

    investment_accounts: List[InvestmentAccount] = field(
        default_factory=list
    )

    insurance_policies: List[InsurancePolicy] = field(
        default_factory=list
    )

    assets: List[Asset] = field(
        default_factory=list
    )

    goals: List[FinancialGoal] = field(
        default_factory=list
    )

  
    def validate(self) -> None:
        """
        Validate the entire financial portfolio.
        """

        self.personal.validate()
        self.income.validate()
        self.expenses.validate()

        for account in self.cash_accounts:
            account.validate()

        for debt in self.debts:
            debt.validate()

        for account in self.investment_accounts:
            account.validate()

        for policy in self.insurance_policies:
            policy.validate()

        for asset in self.assets:
            asset.validate()

        for goal in self.goals:
            goal.validate()

  
    @property
    def total_cash(self) -> float:
        return sum(
            account.balance
            for account in self.cash_accounts
        )

  
    @property
    def total_debt(self) -> float:
        return sum(
            debt.balance
            for debt in self.debts
        )

    @property
    def total_monthly_debt_payments(self) -> float:
        return sum(
            debt.minimum_payment
            for debt in self.debts
        )

    @property
    def total_investments(self) -> float:
        return sum(
            account.balance
            for account in self.investment_accounts
        )

    @property
    def total_monthly_investment_contributions(self) -> float:
        return sum(
            account.monthly_contribution
            for account in self.investment_accounts
        )

   
    @property
    def total_assets(self) -> float:
        return (
            self.total_cash
            + self.total_investments
            + sum(
                asset.current_value
                for asset in self.assets
            )
        )

 
    @property
    def net_worth(self) -> float:
        return self.total_assets - self.total_debt

    @property
    def monthly_surplus(self) -> float:
        """
        Money remaining after regular expenses and
        debt payments.
        """

        return (
            self.income.total_monthly_income
            - self.expenses.total_monthly_expenses
            - self.total_monthly_debt_payments
        )


    @property
    def savings_rate(self) -> float:
        """
        Investment contributions divided by net monthly income.

        This is a simplified savings metric for the first version
        of the application.
        """

        if self.income.net_monthly_income <= 0:
            return 0.0

        return (
            self.total_monthly_investment_contributions
            / self.income.net_monthly_income
        )

  
    @property
    def emergency_fund_months(self) -> float:
        """
        Estimate how many months of expenses the user's
        cash could cover.

        Only accounts explicitly marked as emergency funds
        are included.
        """

        emergency_fund = sum(
            account.balance
            for account in self.cash_accounts
            if account.purpose.lower() == "emergency_fund"
        )

        monthly_expenses = (
            self.expenses.total_monthly_expenses
            + self.total_monthly_debt_payments
        )

        if monthly_expenses <= 0:
            return 0.0

        return round(
            emergency_fund / monthly_expenses,
            2,
        )

     

    @property
    def highest_priority_goal(
        self,
    ) -> Optional[FinancialGoal]:

        if not self.goals:
            return None

        return min(
            self.goals,
            key=lambda goal: goal.priority,
        )




    def summary(self) -> dict:
        """
        Return the most important calculated metrics.

        This output can be passed into your analysis engines.
        """

        return {
            "age": self.personal.age,
            "employment_status": (
                self.personal.employment_status
            ),
            "risk_tolerance": (
                self.personal.risk_tolerance
            ),

            "gross_monthly_income": (
                self.income.gross_monthly_income
            ),

            "net_monthly_income": (
                self.income.net_monthly_income
            ),

            "total_monthly_expenses": (
                self.expenses.total_monthly_expenses
            ),

            "total_cash": self.total_cash,

            "total_debt": self.total_debt,

            "total_monthly_debt_payments": (
                self.total_monthly_debt_payments
            ),

            "total_investments": (
                self.total_investments
            ),

            "total_assets": self.total_assets,

            "net_worth": self.net_worth,

            "monthly_surplus": self.monthly_surplus,

            "savings_rate": self.savings_rate,

            "emergency_fund_months": (
                self.emergency_fund_months
            ),

            "number_of_goals": len(self.goals),

            "number_of_debts": len(self.debts),

            "number_of_investment_accounts": (
                len(self.investment_accounts)
            ),

            "number_of_insurance_policies": (
                len(self.insurance_policies)
            ),
        }




if __name__ == "__main__":

    portfolio = FinancialPortfolio(

        personal=PersonalInformation(
            age=30,
            employment_status="employed",
            dependents=1,
            risk_tolerance="moderate",
        ),

        income=IncomeInformation(
            gross_monthly_income=7000,
            net_monthly_income=5500,
            other_monthly_income=200,
        ),

        expenses=ExpenseInformation(
            housing=1800,
            transportation=500,
            food=600,
            utilities=250,
            insurance=300,
            healthcare=150,
            entertainment=200,
            subscriptions=50,
            other=200,
        ),

        cash_accounts=[
            CashAccount(
                name="Emergency Savings",
                account_type="savings",
                balance=12000,
                interest_rate=0.04,
                monthly_contribution=300,
                purpose="emergency_fund",
            ),

            CashAccount(
                name="Checking",
                account_type="checking",
                balance=3500,
                purpose="general",
            ),
        ],

        debts=[
            DebtItem(
                name="Credit Card",
                debt_type="credit_card",
                balance=5000,
                apr=0.22,
                minimum_payment=150,
            ),

            DebtItem(
                name="Car Loan",
                debt_type="auto_loan",
                balance=15000,
                apr=0.065,
                minimum_payment=350,
                remaining_term_months=48,
            ),
        ],

        investment_accounts=[
            InvestmentAccount(
                name="401(k)",
                account_type="401k",
                balance=45000,
                monthly_contribution=500,
                employer_match=250,
                allocation={
                    "us_stocks": 0.60,
                    "international_stocks": 0.20,
                    "bonds": 0.15,
                    "cash": 0.05,
                },
            ),

            InvestmentAccount(
                name="Roth IRA",
                account_type="roth_ira",
                balance=18000,
                monthly_contribution=300,
                allocation={
                    "us_stocks": 0.70,
                    "international_stocks": 0.20,
                    "bonds": 0.10,
                },
            ),
        ],

        insurance_policies=[
            InsurancePolicy(
                name="Health Insurance",
                insurance_type="health",
                coverage_amount=1000000,
                premium=250,
                deductible=3000,
                employer_provided=True,
            ),

            InsurancePolicy(
                name="Auto Insurance",
                insurance_type="auto",
                coverage_amount=100000,
                premium=120,
                deductible=1000,
            ),
        ],

        assets=[
            Asset(
                name="Car",
                asset_type="vehicle",
                current_value=22000,
                associated_debt=15000,
            ),
        ],

        goals=[
            FinancialGoal(
                name="Emergency Fund",
                target_amount=18000,
                current_amount=12000,
                target_date=date(2027, 6, 1),
                priority=1,
                category="emergency_fund",
            ),

            FinancialGoal(
                name="House Down Payment",
                target_amount=80000,
                current_amount=20000,
                target_date=date(2030, 6, 1),
                priority=2,
                category="housing",
            ),

            FinancialGoal(
                name="Retirement",
                target_amount=2000000,
                current_amount=63000,
                target_date=date(2060, 1, 1),
                priority=3,
                category="retirement",
            ),
        ],
    )

    portfolio.validate()

    print("FINANCIAL PORTFOLIO")
    print("=" * 50)

    summary = portfolio.summary()

    for key, value in summary.items():
        print(f"{key}: {value}")