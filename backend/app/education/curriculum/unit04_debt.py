"""Unit 4: borrowing, and getting out of debt."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("debt", "Debt, Without the Dread", "How interest works, what to pay first, and when borrowing makes sense.", "⛓️", "coral", [
    lesson("apr_basics", "APR and how interest really works", 5, [
        card("The price of borrowing", "**APR** (annual percentage rate) is the yearly cost of borrowing, shown as a percentage. Lenders must show it, so you can compare offers. "
             "Credit cards often charge 20% or more. Auto loans and mortgages usually charge much less."),
        card("The minimum payment trap", "A card with **$5,000** at **24% APR** charges about **$100** in interest in the first month (5,000 × 0.24 ÷ 12). "
             "If the minimum payment is $125, only **$25** reduces the debt. That is why paying only the minimum takes years."),
        card("Pay in full when you can", "If you pay your whole card balance by the due date each month, most cards charge **no interest** on purchases. "
             "Cards are a tool for convenience and rewards, not for borrowing, unless you have a plan to pay it off."),
    ], [
        num("A card has a $5,000 balance at 24% APR. About how much interest is charged in the first month?", 100, "5,000 × 0.24 ÷ 12 = $100.", 1, "$"),
        mc("You pay only the minimum on a card. What usually happens?", ["The debt is gone in a year", "Most of the payment goes to interest and the debt lingers", "Interest stops"], 1,
           "The minimum is set low, so interest takes a big share and the balance shrinks slowly."),
        tf("If you pay the full statement balance by the due date, you usually pay no interest on purchases.", True, "This is called the grace period. It usually does not apply to cash advances."),
    ], [("CFPB: What is an APR?", "https://www.consumerfinance.gov/ask-cfpb/what-is-the-difference-between-a-credit-cards-interest-rate-and-the-apr-en-47/")],
        ("apr", "minimum_payment", "variable_rate", "high_interest_debt")),

    lesson("payoff_methods", "Avalanche or snowball?", 5, [
        card("Two proven plans", "Pay the **minimum on every debt**, then put all the extra money on one debt. The **avalanche** method targets the **highest interest rate** first, which costs the least. "
             "The **snowball** method targets the **smallest balance** first, which gives quick wins."),
        card("A worked example", "You owe a $3,000 card at 24%, an $8,000 car loan at 7% and a $1,500 loan at 12%, and can pay $500 a month in total. "
             "Both plans finish in about **29 months**. The avalanche pays about **$1,507** in interest, and the snowball about **$1,694**. "
             "The gap is **about $190**, so the best plan is the one you will stick with."),
        card("Lower the rate, too", "A **0% balance transfer** card or a lower-rate personal loan can cut interest, but watch for transfer fees (often 3% to 5%) and for the date the 0% ends. "
             "Do not add new debt while you pay the old debt down."),
    ], [
        mc("Which method saves the most interest?", ["Snowball", "Avalanche", "They always cost the same"], 1, "Paying the highest rate first reduces total interest the most."),
        tf("The snowball method may be better for you if you need quick wins to stay motivated.", True,
           "Staying with the plan matters more than a small difference in interest."),
        num("In the example, about how many dollars more interest does the snowball cost than the avalanche?", 187, "1,694 − 1,507 = $187.", 5, "$"),
    ], [("CFPB: Consumer tools", "https://www.consumerfinance.gov/consumer-tools/"), ("Gal & McShane (2012): Can small victories help win the war? Journal of Marketing Research", "")],
        ("high_interest_debt", "apr", "minimum_payment")),

    lesson("student_loans", "Student loans in plain English", 4, [
        card("Federal and private", "**Federal loans** come from the government. They offer protections such as payment plans based on income and pauses for hardship. **Private loans** come from banks "
             "and usually have fewer protections. Federal first, private last."),
        card("Know your numbers", "Log in at **studentaid.gov** to see every federal loan, its balance, its rate and your servicer. Make a list. The federal repayment plans and forgiveness rules "
             "have changed in recent years and may change again, so always check studentaid.gov for the current ones."),
        card("Compare against the alternatives", "A loan at 3% costs less than a card at 24%, so it can make sense to pay it slower and invest or build savings. "
             "A loan at 8% or more usually deserves faster payments. **Refinancing** federal loans into a private loan means giving up the federal protections, so do it only if you are sure."),
    ], [
        mc("Where can you see all of your federal student loans?", ["Your credit card statement", "studentaid.gov", "Your employer's HR page"], 1, "studentaid.gov lists your federal loans and servicers."),
        tf("Refinancing federal loans into a private loan keeps your federal protections.", False, "Private loans do not carry federal protections such as income-based plans."),
        mc("You have a 3% student loan, a 24% card and a small emergency fund. What is usually the smartest order?", ["Pay the student loan first", "Pay the card first", "Pay both equally"], 1,
           "The highest-rate debt costs the most, so tackle it first while paying minimums on the rest."),
    ], [("Federal Student Aid", "https://studentaid.gov/"), ("CFPB: Student loans", "https://www.consumerfinance.gov/consumer-tools/student-loans/")],
        ("apr", "high_interest_debt")),

    lesson("good_bad_debt", "Good debt, bad debt and DTI", 4, [
        card("It depends on the price and the purpose", "Debt can build something (a home, an education that raises income) or pay for something that is gone. The warning signs are a **high rate**, "
             "a loan **longer than the item lasts**, and a payment that squeezes your budget."),
        card("Debt-to-income ratio", "**DTI** is your monthly debt payments divided by your gross monthly income. If you pay **$1,500** in debts and earn **$5,000** before tax, your DTI is "
             "**30%**. Lenders look at it closely. Many like to see it below about 36%, and 43% has long been a common upper limit for mortgages."),
        card("Using the number", "To lower DTI, you can pay down debt or raise income. The SalaryStrat Dashboard scores full marks at 10% or below and zero at 50% or more. "
             "Before you take on a new payment, add it to your debts and see what DTI becomes."),
    ], [
        num("Debt payments are $1,500 a month and gross income is $5,000. What is the DTI, in percent?", 30, "1,500 ÷ 5,000 = 0.30 = 30%.", 0, "%"),
        mc("Which is a sign of risky debt?", ["A fixed rate lower than inflation", "A high rate on something that loses value", "A payment well inside your budget"], 1, "High cost on an item that loses value is the risky mix."),
        tf("DTI uses your after-tax pay.", False, "DTI divides monthly debt payments by gross (before-tax) income."),
    ], [("CFPB: What is a debt-to-income ratio?", "https://www.consumerfinance.gov/ask-cfpb/what-is-a-debt-to-income-ratio-why-is-the-43-debt-to-income-ratio-important-en-1791/")],
        ("dti", "debt", "high_interest_debt")),

    lesson("debt_trouble", "When debt gets out of hand", 4, [
        card("Act early", "If you are missing payments, call the lender **before** you fall behind. Many offer hardship plans, lower rates or payment pauses. Ask what they can do in writing."),
        card("Get help you can trust", "**Nonprofit credit counseling** agencies (look for members of the **NFCC**) can build a **debt management plan**: one monthly payment, often at lower rates. "
             "Avoid companies that charge big upfront fees or promise to erase your debt."),
        card("Your rights with collectors", "Under the **Fair Debt Collection Practices Act**, collectors cannot harass you. You can ask for **written validation** of the debt, usually within 30 days "
             "of their first notice. Do not pay a debt you do not recognise until it is validated."),
    ], [
        mc("You can't make next month's payments. What is the best first move?", ["Ignore the lender", "Call the lender before you miss the payment", "Take out a new card"], 1, "Lenders usually have more options before you fall behind."),
        tf("A debt settlement company that asks for large fees before doing anything is a good sign.", False, "Large upfront fees are a warning sign. Use nonprofit credit counseling first."),
        mc("A collector calls about an old debt. What can you ask for?", ["Written validation of the debt", "To skip the debt for free", "Their personal address"], 0, "You have the right to ask for written validation."),
    ], [("CFPB: Debt collection", "https://www.consumerfinance.gov/consumer-tools/debt-collection/"), ("NFCC: National Foundation for Credit Counseling", "https://www.nfcc.org/")],
        ("minimum_payment", "dti")),
], checked="December 2026")
