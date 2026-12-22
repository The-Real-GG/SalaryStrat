"""What each page of the app shows, in plain words, so the assistant can explain it. Static text: keep it in step with the
pages. It contains no user data. Kept short because free AI tiers limit tokens per minute."""

APP_GUIDE = (
    "SalaryStrat is a personal-finance planner. Pages: Dashboard (scores, action plan, budget, Kelly stock share), "
    "My Portfolio (the numbers the person types in), Next Dollar (where each extra dollar of savings should go), "
    "IRA Tracker (Roth/traditional IRA limits and contributions), Account (profile)."
)

PAGE_GUIDES = {
    "dashboard": (
        "DASHBOARD sections. (1) Score method switch: SalaryStrat score, Benchmark scorecard, or CFPB Financial Well-Being. "
        "SalaryStrat score 0-100 = weighted sub-scores: emergency fund 25%, debt 25%, savings 20%, retirement 15%, insurance 10%, "
        "investment 5%. Grades: Excellent 90+, Good 75+, Fair 60+, otherwise At Risk. The primary bottleneck is the weakest area. "
        "Benchmark scorecard: five ratios against published targets (emergency fund 3-6 months of expenses, housing 28% and total "
        "debt 36% of gross income, retirement saving 15% of income, Fidelity retirement-savings multiples by age), averaged; missing "
        "data is left unscored. CFPB scale: a 10-question survey about how secure the person feels; the CFPB sets no cut-offs. "
        "(2) Action plan: prioritised steps (priority 1 most urgent) with the monthly amount and which sub-score each improves. "
        "(3) Where your money goes: needs/wants/savings budget against 50/30/20-style targets. "
        "(4) Investing: how much in stocks? This is the Kelly criterion card. The Kelly criterion sizes a position to maximise "
        "long-run growth: share = (expected stock return - risk-free rate) / volatility squared. With historical US numbers "
        "(stocks 11.85% a year, volatility 19.4%, T-bills 3.41%, Damodaran 1928-2025) full Kelly is about 224%, which would mean "
        "borrowing, so it is not used directly. The app uses a fraction of it (25% conservative, 35% moderate, 50% aggressive; "
        "these fractions are the app's own choice), never more than 100% stocks, and a lower ceiling when the retirement target is "
        "near (40% stocks at 5 years or less, 60% at 10, 80% at 15). The result is a suggested stock share to compare with the "
        "person's current stock share; within 10 points counts as in line. Kelly is very sensitive to the return assumed, so the "
        "card has editable assumptions and a what-if chart. It is educational, not advice, and says nothing about taxes, "
        "single-stock risk or the person's comfort with drops."
    ),
    "portfolio": (
        "MY PORTFOLIO tabs hold the inputs everything else is computed from: income, expenses (needs/wants/savings), cash accounts, "
        "debts (balance, APR, minimum payment), investment accounts and holdings, insurance, goals. Missing or zero inputs make "
        "scores incomplete. Changing numbers here changes the dashboard after saving."
    ),
    "cascade": (
        "NEXT DOLLAR ranks where each extra dollar of monthly saving should go: employer match first, then high-interest debt, HSA, "
        "Roth IRA, 401(k)/403(b) up to the limit, then taxable investing. Each step shows the monthly amount, annual limit, "
        "estimated tax saved, and why. The tax profile tab holds state tax rate and plan details; tax figures are estimates."
    ),
    "forecast": (
        "FORECAST plays out thousands of possible futures for the person's net worth from today's age to a chosen end age, using their "
        "balances, debts, monthly saving and retirement spending, and shows the range: a typical (median) path, a middle-half band and a "
        "middle-80% band. It shows the chance of reaching a retirement target (spending divided by 4%), the chance the money lasts, and, "
        "for any age they pick, the spread of net worth with the chance of reaching an amount they type. Amounts can be in today's "
        "dollars. The assumptions panel holds stock and bond returns, volatility, inflation, stock share, saving, retirement age and "
        "an option to replay real years (1928-2025). It is a model of ranges, not a prediction, and leaves out taxes and Social Security "
        "unless entered."
    ),
    "ira": (
        "IRA TRACKER follows each IRA's yearly contribution limit (higher from age 50), contributions so far this year, remaining "
        "room, the five-year rule for Roth withdrawals, and a withdrawal simulator."
    ),
    "account": (
        "ACCOUNT holds the person's profile (age is needed for several scores) and data controls. The AI assistant is optional: "
        "it only receives a numbers-only summary of the current page and the question."
    ),
}

STARTERS = {
    "dashboard": ["What does the Kelly section mean for my investments?", "Why is my score what it is?",
                  "What should I do first?"],
    "portfolio": ["What should I fill in first?", "Why do my scores need this information?"],
    "cascade": ["Why is my employer match first?", "What does this plan mean for me?"],
    "forecast": ["How do I read this chart?", "Why is the typical line below the dashed line?"],
    "ira": ["How do the IRA limits work?", "What is the five-year rule?"],
    "account": ["What does the assistant see about me?"],
}
