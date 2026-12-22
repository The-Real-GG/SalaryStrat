"""Unit 3: cash, banking and the safety net."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("safety_net", "Banking & Your Safety Net", "Where to keep your cash, how much to keep, and how to keep it safe.", "🛟", "teal", [
    lesson("emergency_fund", "The emergency fund", 4, [
        card("What it is for", "An **emergency fund** is cash set aside for surprises: a job loss, a medical bill, a car repair. Its job is to keep you from using credit cards "
             "or selling investments at a bad time. It is not for sales or vacations."),
        card("How much", "A common target is **three to six months of essential expenses**. People with less stable income, dependents or one income in the household aim "
             "higher. SalaryStrat uses 6, 7.5 or 9 months depending on how stable your job is. If your needs cost **$3,000 a month**, three months is **$9,000** and six months is **$18,000**."),
        card("Build it in steps", "Do not wait until you have six months to feel safe. A **starter fund of about $1,000 to one month of expenses** stops most small shocks. "
             "Then grow it while you also capture any employer match. Keep it somewhere safe and easy to reach, not invested in stocks."),
    ], [
        num("Your essential expenses are $3,000 a month. How much is six months of them?", 18000, "3,000 × 6 = $18,000.", 0, "$"),
        mc("Where should an emergency fund be kept?", ["Mostly in stocks for growth", "In an insured account you can reach quickly", "In a long-term CD with a penalty to withdraw"], 1,
           "The goal is safety and quick access, not growth."),
        tf("A first goal of one month of expenses is better than waiting until you can save six months.", True, "A starter fund protects you against most small shocks while you build toward the full amount."),
    ], [("CFPB: An essential guide to building an emergency fund", "https://www.consumerfinance.gov/an-essential-guide-to-building-an-emergency-fund/")],
        ("emergency_fund", "months_covered")),

    lesson("where_cash", "Where to keep your cash", 4, [
        card("Banks, credit unions and APY", "A checking account is for paying bills. A **savings account** earns interest. **APY** (annual percentage yield) is the yearly return including compounding. "
             "Compare APYs: **$10,000** at 0.5% earns about **$50** a year. At 4% it earns about **$400**. Online banks and credit unions often pay more."),
        card("Insurance on your deposits", "In the US, the **FDIC** (banks) and **NCUA** (credit unions) insure deposits up to **$250,000 per depositor, per bank, per ownership category**. "
             "If the bank fails, you are paid back up to that limit. Check that your bank is FDIC insured at fdic.gov."),
        card("Other safe places", "**High-yield savings accounts** are bank accounts that pay more. **Money market accounts** are similar bank accounts. **Money market funds** are investment funds "
             "that hold short-term debt, and they are not FDIC insured. **Treasury bills** are short-term loans to the US government, and their interest is exempt from state income tax. "
             "**CDs** lock money for a set time for a set rate, with a penalty to leave early."),
    ], [
        num("How much interest does $10,000 earn in a year at 4%? (Ignore compounding.)", 400, "10,000 × 0.04 = $400.", 0, "$"),
        mc("What does FDIC insurance cover?", ["Stocks bought through a bank", "Deposits at an insured bank, up to $250,000 per depositor per category", "Any loss on a money market fund"], 1,
           "FDIC covers deposit accounts, not investments."),
        tf("A money market fund is the same thing as an FDIC-insured savings account.", False,
           "A money market fund is an investment fund. It is usually very safe but is not FDIC insured."),
    ], [("FDIC: deposit insurance", "https://www.fdic.gov/resources/deposit-insurance/"), ("TreasuryDirect: Treasury bills", "https://www.treasurydirect.gov/marketable-securities/treasury-bills/")],
        ("cash_accounts", "apy", "treasury_and_ibonds")),

    lesson("ibonds_tbills", "Treasuries and I bonds", 3, [
        card("Loans to the government", "When you buy a **Treasury bill, note or bond**, you lend to the US government and it pays you interest. They are widely seen as among the safest "
             "investments. Their interest is taxed by the federal government but not by states."),
        card("I bonds", "An **I bond** pays a rate that has two parts: a fixed rate and an inflation rate that resets every six months. You can buy up to **$10,000 a year per person** "
             "online at TreasuryDirect. You cannot cash them in for the first **12 months**, and cashing in before **5 years** costs you the last three months of interest."),
        card("When they fit", "Treasuries and I bonds fit money you will need in a few months to a few years, beyond your emergency cash. They are not a way to get rich. "
             "They are a way to avoid losing money while earning something."),
    ], [
        mc("Who do you lend to when you buy a Treasury bill?", ["A bank", "The US government", "A big company"], 1, "Treasuries are loans to the federal government."),
        tf("You can cash in an I bond at any time with no limits.", False, "They are locked for the first 12 months, and cashing in before 5 years costs three months of interest."),
        mc("Which tax statement about Treasury interest is true?", ["It is exempt from federal tax", "It is exempt from state income tax", "It is never taxed"], 1,
           "Treasury interest is taxed by the federal government and exempt from state and local income tax."),
    ], [("TreasuryDirect: I bonds", "https://www.treasurydirect.gov/savings-bonds/i-bonds/"), ("TreasuryDirect: Treasury bills", "https://www.treasurydirect.gov/marketable-securities/treasury-bills/")],
        ("treasury_and_ibonds", "risk_free_rate")),

    lesson("scams", "Protecting your money from fraud", 4, [
        card("The common pattern", "Almost every scam has the same pieces: **urgency** ('act now'), **fear or greed** (a locked account or a once-in-a-lifetime return), and a request to "
             "**move money in a way that cannot be undone**, such as gift cards, wire transfers or crypto. Real banks and agencies do not demand these."),
        card("Rules that stop most of it", "**Never share a one-time code**, even with someone who says they are your bank. **Hang up and call** the number on your card. A bank will "
             "never ask you to move money to a 'safe account'. Turn on **two-step sign-in** and use a password manager."),
        card("Lock your credit", "A **credit freeze** is free and stops anyone opening new credit in your name. You can lift it when you apply for credit. If you are a victim, report it at "
             "**IdentityTheft.gov** and **reportfraud.ftc.gov**."),
    ], [
        tf("A real bank may ask you to move your money to a 'safe account' if fraud is found.", False, "This is a classic scam. Banks do not ask you to do this."),
        mc("Someone calls saying they are your bank and asks you to read out a code just texted to you. What do you do?", ["Read it, since they already know your name", "Hang up and call the number on your card", "Read half of it"], 1,
           "Codes are the keys to your account. Never share them, and call back on a number you trust."),
        mc("What does a credit freeze do?", ["Stops new accounts being opened in your name", "Raises your credit score", "Blocks all your current cards"], 0,
           "A freeze keeps lenders from viewing your report to open new credit. Your existing accounts keep working."),
    ], [("FTC: How to avoid a scam", "https://consumer.ftc.gov/articles/how-avoid-scam"), ("CFPB: Place or lift a credit freeze", "https://www.consumerfinance.gov/ask-cfpb/")],
        ()),
], checked="December 2026")
