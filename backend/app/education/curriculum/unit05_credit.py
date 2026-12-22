"""Unit 5: credit scores and the biggest purchases most people make."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("credit", "Credit & Big Purchases", "How scores work, and how to buy a car or a home without a bad surprise.", "🔑", "gold", [
    lesson("credit_scores", "How credit scores work", 5, [
        card("What a score is", "A **credit score** (usually 300 to 850) estimates how likely you are to repay. Lenders use it to decide whether to lend and at what rate. "
             "A higher score can save thousands of dollars in interest. Your score does not include your income."),
        card("The five ingredients", "A **FICO score** uses: **payment history 35%**, **amounts owed 30%**, **length of credit history 15%**, **new credit 10%** and **credit mix 10%**. "
             "So the two big levers are paying on time, always, and not using too much of your available credit."),
        card("Utilization", "Your **credit utilization** is the balance divided by the limit. A $2,000 balance on a $10,000 limit is **20%**. Lower is better, and many people with top scores stay under 10%. "
             "Late payments can stay on your report for seven years, so set up autopay for at least the minimum."),
    ], [
        num("A card has a $2,000 balance and a $10,000 limit. What is the utilization, in percent?", 20, "2,000 ÷ 10,000 = 20%.", 0, "%"),
        mc("Which factor counts the most in a FICO score?", ["Payment history", "Your income", "The number of cards you own"], 0, "Payment history is 35%. Income is not part of the score."),
        tf("Paying all of your bills on time is the single best thing for your score.", True, "Payment history is the biggest ingredient, so on-time payments matter most."),
    ], [("myFICO: What's in my FICO Scores?", "https://www.myfico.com/credit-education/whats-in-your-credit-score"),
        ("CFPB: Credit reports and scores", "https://www.consumerfinance.gov/consumer-tools/credit-reports-and-scores/")], ("apr", "dti")),

    lesson("credit_reports", "Your credit report and building credit", 4, [
        card("Check your reports", "You can get your free credit reports from the three big bureaus (**Equifax, Experian and TransUnion**) at **AnnualCreditReport.com**, "
             "the only site authorised by federal law. Look for accounts you do not recognise and wrong late payments. Dispute errors in writing."),
        card("Starting from zero", "If you have no credit, options include a **secured card** (you put down a deposit), a **credit-builder loan**, or being added as an authorised user on a trusted person's card. "
             "Use a small amount, pay in full, and keep the account open."),
        card("Avoid common slips", "Closing your oldest card can shorten your history and raise your utilization. Applying for many cards at once adds inquiries. "
             "Both effects fade over time, but the best approach is slow and steady."),
    ], [
        mc("Where do you get your free credit reports?", ["AnnualCreditReport.com", "Any site with 'free score' in the name", "Your bank's ads"], 0, "AnnualCreditReport.com is the official site."),
        tf("Checking your own credit report lowers your score.", False, "Checking your own report is a 'soft' look and does not affect your score."),
        mc("You have no credit history. Which is a sensible way to start?", ["Open ten cards at once", "A secured card used lightly and paid in full", "Take a large loan"], 1, "Small, steady, on-time use builds a history."),
    ], [("AnnualCreditReport.com", "https://www.annualcreditreport.com/"), ("CFPB: How do I get and keep a good credit score?", "https://www.consumerfinance.gov/consumer-tools/credit-reports-and-scores/")],
        ("apr",)),

    lesson("car_buying", "Buying a car without overpaying", 4, [
        card("Look at total cost", "The monthly payment hides the real price. A **$30,000** loan at 7% costs **$594** a month over **60 months** (about **$5,642** interest). "
             "Stretched to **84 months**, the payment is **$453** but the interest is **$8,034**. That is about **$2,400** more for a lower payment."),
        card("A helpful rule", "A popular rule of thumb is **20/4/10**: put down **20%**, finish the loan in **four years or less**, and keep total car costs (payment, insurance, fuel) under about "
             "**10% of your gross income**. Cars lose value fast, so a long loan can leave you owing more than the car is worth."),
        card("Shop the loan first", "Get **pre-approved** by a bank or credit union before you walk into the dealership. Compare the **APR**, not just the monthly payment. "
             "A car that is a few years old has already taken its biggest drop in value."),
    ], [
        mc("Why is an 84-month loan risky?", ["The payment is always higher", "Interest adds up and you may owe more than the car is worth", "It hurts your credit permanently"], 1,
           "Long loans have lower payments but cost more in interest and keep you 'upside down' for longer."),
        tf("You should compare car loans by APR and total cost, not only by monthly payment.", True, "A low payment can come from stretching a loan, which costs more."),
        num("In the example, about how many dollars more interest does the 84-month loan cost than the 60-month loan?", 2392, "8,034 − 5,642 = $2,392.", 10, "$"),
    ], [("CFPB: Buying a car", "https://www.consumerfinance.gov/consumer-tools/auto-loans/"), ("FTC: Understanding vehicle financing", "https://consumer.ftc.gov/articles/understanding-vehicle-financing")],
        ("apr",)),

    lesson("mortgages", "How a mortgage works", 6, [
        card("The basics", "A **mortgage** is a loan to buy a home, with the home as collateral. Each payment covers **principal** (the loan itself) and **interest**, and early on most of it is interest. "
             "A **$300,000** loan at 6.5% over **30 years** costs **$1,896** a month in principal and interest, about **$383,000** of interest over the life of the loan."),
        card("Other costs", "The payment is not the whole bill. Add **property tax**, **homeowners insurance** and **maintenance** (a common estimate is about 1% of the home's value per year). "
             "With less than 20% down, you usually pay **private mortgage insurance (PMI)**. **Closing costs** are often 2% to 5% of the loan."),
        card("Fixed or adjustable", "A **fixed-rate** loan keeps the same rate for life. An **adjustable-rate** mortgage starts lower, then can rise. A shorter loan, such as 15 years, has a higher payment "
             "but far less total interest. Check your numbers: housing costs above roughly 28% of gross income often strain a budget."),
    ], [
        mc("Which is part of the true monthly cost of owning a home?", ["Principal and interest only", "Principal, interest, taxes, insurance and upkeep", "The down payment"], 1,
           "Taxes, insurance and maintenance are real, regular costs."),
        tf("With a 30-year mortgage, the early payments are mostly principal.", False, "Early on, most of each payment goes to interest."),
        mc("What is PMI?", ["Insurance that protects the lender when your down payment is under 20%", "A tax on home sales", "A free credit score"], 0, "PMI protects the lender, and you pay for it, until you have enough equity."),
    ], [("CFPB: Owning a Home", "https://www.consumerfinance.gov/owning-a-home/"), ("CFPB: What is private mortgage insurance?", "https://www.consumerfinance.gov/ask-cfpb/what-is-private-mortgage-insurance-en-122/")],
        ("apr", "variable_rate", "dti")),

    lesson("rent_vs_buy", "Rent or buy?", 4, [
        card("Not a clear winner", "Buying is not always better than renting. A home builds **equity** as you pay down the loan and as prices rise, but it has costs a renter does not pay: "
             "interest, taxes, insurance, repairs, and selling costs of around 5% to 6% when you leave."),
        card("The time rule", "Because buying and selling are expensive, buying usually pays off only if you will stay **about five years or more**. If you may move sooner, renting is often cheaper."),
        card("A fair comparison", "Compare the full yearly cost of owning with rent, **and** the return you could earn by investing the down payment instead. "
             "Use a rent-versus-buy calculator and run the numbers with your local prices, not national averages."),
    ], [
        tf("Buying is always cheaper than renting in the long run.", False, "It depends on prices, rates, how long you stay and what else you do with the money."),
        mc("About how long should you plan to stay for buying to usually make sense?", ["Six months", "Around five years or more", "One year"], 1, "Buying and selling costs take years to earn back."),
        mc("What is home equity?", ["The value of your home minus what you owe on it", "Your yearly property tax", "Your down payment only"], 0, "Equity is what you own: value minus the loan balance."),
    ], [("CFPB: Owning a Home", "https://www.consumerfinance.gov/owning-a-home/")], ("net_worth", "assets", "debt")),
], checked="December 2026")
