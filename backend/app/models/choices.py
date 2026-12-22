"""
Dropdown choices shown in the UI: ordered (stored value, label shown to the user).

The stored values are what the database and the financial engine understand; labels are only for
display. models/types.py derives its validation sets from these lists so the two can never disagree.
"""

CASH_ACCOUNT_CHOICES = [
    ("checking", "Checking"), ("savings", "Savings"), ("high_yield_savings", "High-yield savings"),
    ("money_market", "Money market"), ("cd", "Certificate of deposit (CD)"),
    ("cash_management", "Cash management account"), ("treasury_bills", "Treasury bills"),
    ("series_i_bond", "Series I / EE savings bonds"), ("cash", "Physical cash"), ("other", "Other"),
]
CASH_PURPOSE_CHOICES = [
    ("general", "General savings"), ("emergency", "Emergency fund"), ("health", "Health / medical costs"),
    ("down_payment", "Home down payment"), ("home_repairs", "Home repairs"), ("car", "Car / vehicle"),
    ("education", "Education"), ("vacation", "Vacation / travel"), ("wedding", "Wedding / big event"),
    ("holiday", "Holidays & gifts"), ("taxes", "Taxes"), ("business", "Business"),
    ("retirement", "Retirement"), ("other", "Other"),
]
DEBT_CHOICES = [
    ("credit_card", "Credit card"), ("mortgage", "Mortgage"), ("home_equity", "Home equity loan / HELOC"),
    ("auto_loan", "Auto loan"), ("student_loan", "Student loan"), ("personal_loan", "Personal loan"),
    ("medical", "Medical debt"), ("buy_now_pay_later", "Buy now, pay later"), ("payday_loan", "Payday loan"),
    ("business_loan", "Business loan"), ("tax_debt", "Tax debt"), ("family_loan", "Loan from family or friends"),
    ("other", "Other"),
]
# Retirement accounts drive the retirement projection; HSA counts as health reserves; the rest only
# feed the investment-allocation analysis.
INVESTMENT_ACCOUNT_CHOICES = [
    ("401K", "401(k)"), ("ROTH_401K", "Roth 401(k)"), ("403B", "403(b)"), ("ROTH_403B", "Roth 403(b)"),
    ("457B", "457(b)"), ("TRADITIONAL_IRA", "Traditional IRA"), ("ROTH_IRA", "Roth IRA"),
    ("SEP_IRA", "SEP IRA"), ("SIMPLE_IRA", "SIMPLE IRA"), ("HSA", "Health Savings Account (HSA)"),
    ("529", "529 college savings"), ("TAXABLE", "Taxable brokerage"), ("OTHER", "Other"),
]
RETIREMENT_ACCOUNT_TYPES = {"401K", "ROTH_401K", "403B", "ROTH_403B", "457B", "TRADITIONAL_IRA",
                            "ROTH_IRA", "SEP_IRA", "SIMPLE_IRA"}
# Asset classes must stay these four: the allocation engine compares against stock / bond / cash targets.
HOLDING_CHOICES = [("EQUITIES", "Stocks / stock funds"), ("FIXED_INCOME", "Bonds / bond funds"),
                   ("CASH", "Cash & equivalents"), ("OTHER", "Other (real estate, crypto, commodities…)")]
INSURANCE_CHOICES = [
    ("health", "Health"), ("life", "Life"), ("disability", "Disability"), ("dental", "Dental"),
    ("vision", "Vision"), ("auto", "Auto"), ("home", "Homeowners"), ("renters", "Renters"),
    ("umbrella", "Umbrella / liability"), ("long_term_care", "Long-term care"), ("pet", "Pet"), ("other", "Other"),
]
PREMIUM_FREQUENCY_CHOICES = [("monthly", "Monthly"), ("quarterly", "Quarterly"),
                             ("semiannual", "Twice a year"), ("annual", "Yearly")]
PRETAX_CHOICES = [
    ("401k", "401(k) / 403(b) contribution"), ("457b", "457(b) contribution"), ("hsa", "HSA contribution"),
    ("fsa", "Healthcare FSA"), ("dependent_care_fsa", "Dependent-care FSA"), ("commuter", "Commuter benefits"),
    ("pension", "Pension contribution"), ("other", "Other"),
]
ASSET_CHOICES = [
    ("real_estate", "Primary home"), ("rental_property", "Rental property"), ("land", "Land"),
    ("vehicle", "Vehicle"), ("boat_rv", "Boat / RV"), ("business", "Business ownership"),
    ("valuables", "Jewelry & valuables"), ("collectibles", "Art & collectibles"), ("other", "Other"),
]
GOAL_CHOICES = [
    ("emergency", "Emergency fund"), ("education", "Education / college"), ("housing", "Home purchase"),
    ("home_improvement", "Home improvement"), ("vehicle", "Vehicle"), ("travel", "Travel"),
    ("wedding", "Wedding / family event"), ("retirement", "Retirement"), ("business", "Start a business"),
    ("debt_payoff", "Pay off debt"), ("major_purchase", "Major purchase"), ("general", "General"), ("other", "Other"),
]
EMPLOYMENT_CHOICES = [("employed", "Employed"), ("self_employed", "Self-employed"), ("unemployed", "Unemployed"),
                      ("student", "Student"), ("retired", "Retired"), ("other", "Other")]
STABILITY_CHOICES = [("high", "Stable (steady salaried income)"), ("medium", "Variable (commission, seasonal or contract)"),
                     ("low", "Unstable (freelance or irregular)")]
RISK_CHOICES = [("conservative", "Conservative"), ("moderate", "Moderate"), ("aggressive", "Aggressive")]
# How a paycheck amount is quoted (Step 6). The same basis keys are understood by services/salary.py.
PAY_BASIS_CHOICES = [("year", "per year"), ("month", "per month"), ("semimonthly", "twice a month"),
                     ("biweekly", "every 2 weeks"), ("week", "per week"), ("hour", "per hour")]
# Budget (Step 7). The ten categories are the same ten the engine has always read (Expenses columns).
EXPENSE_CATEGORY_CHOICES = [
    ("housing", "Housing"), ("transportation", "Transportation"),
    ("food", "Food & groceries"), ("utilities", "Utilities & phone"), ("insurance", "Insurance premiums"),
    ("healthcare", "Healthcare out-of-pocket"), ("education", "Education & childcare"),
    ("entertainment", "Entertainment & dining out"), ("subscriptions", "Subscriptions"), ("other", "Everything else")]
BUDGET_BUCKET_CHOICES = [("need", "Need"), ("want", "Want")]
EXPENSE_KIND_CHOICES = [("fixed", "Fixed"), ("flexible", "Flexible")]
EXPENSE_FREQUENCY_CHOICES = [("monthly", "Monthly"), ("weekly", "Weekly"), ("biweekly", "Every 2 weeks"),
                             ("quarterly", "Every 3 months"), ("semiannual", "Twice a year"), ("annual", "Yearly")]
HOUSEHOLD_CHOICES = [("single", "Just me (one income)"), ("dual", "Me and a partner (two incomes)")]


def values(choices) -> set:
    return {value for value, _ in choices}


def labels(choices) -> dict:
    return dict(choices)

# ---- Step 8: tax profile and saved links
HSA_COVERAGE_CHOICES = [("none", "No high-deductible health plan"), ("self", "HDHP, just me"),
                        ("family", "HDHP, family coverage")]
LINK_CATEGORY_CHOICES = [("brokerage", "Brokerage / investing"), ("retirement", "Retirement (401k, IRA)"),
                         ("hsa", "HSA"), ("bank", "Bank / savings"), ("cd", "CDs / bonds"),
                         ("debt", "Loans & credit cards"), ("insurance", "Insurance"), ("tax", "Taxes"),
                         ("other", "Other")]


# ---- Step 9: score methods
SCORE_METHOD_CHOICES = [("salarystrat", "SalaryStrat score"), ("benchmark", "Benchmark scorecard"),
                        ("cfpb", "CFPB Financial Well-Being")]
