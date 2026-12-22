"""Unit 2: knowing where the money goes."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("budgeting", "Budgeting & Cash Flow", "Make a plan for your pay that you can actually follow.", "🧾", "gold", [
    lesson("needs_wants", "Needs, wants and your surplus", 4, [
        card("Two buckets and a gap", "**Needs** are costs you must cover to live and work: housing, food, utilities, transport, insurance, minimum debt payments. "
             "**Wants** are everything you choose. What is left after both is your **monthly surplus**, and it is the money that builds your future."),
        card("The 50/30/20 guideline", "US senator and professor Elizabeth Warren popularised a simple split of take-home pay: **50% needs, 30% wants, 20% savings and "
             "extra debt payments**. It is a starting point, not a law. In an expensive city needs may be 60%. That is fine if you plan for it."),
        card("A worked example", "Take-home pay is **$4,000**. The guideline gives $2,000 for needs, $1,200 for wants and $800 to savings or debt. "
             "If your needs are already $2,600, you can still save by trimming wants to $800 and saving $600."),
    ], [
        num("Take-home pay is $4,000. What does the 50/30/20 guideline suggest for savings and extra debt payments?", 800, "20% × 4,000 = $800.", 0, "$"),
        mc("Which of these is usually a need?", ["Streaming subscriptions", "Rent or mortgage", "Takeout dinners"], 1, "Housing is a cost you must cover. The others are choices."),
        tf("The 50/30/20 split is a rule you must follow exactly.", False, "It is a guideline. What matters is that your plan adds up and you can keep to it."),
    ], [("Warren & Tyagi (2005): All Your Worth", ""), ("CFPB: budgeting tools", "https://www.consumerfinance.gov/consumer-tools/")],
        ("needs_wants", "monthly_surplus", "take_home_pay")),

    lesson("pay_yourself_first", "Pay yourself first", 3, [
        card("Flip the order", "Most people pay bills, spend, then save what is left, which is often nothing. **Paying yourself first** means the savings move the day you are paid, "
             "and you spend what remains."),
        card("Automate it", "Set up automatic transfers to your emergency fund, retirement and any goals. Split a direct deposit if your employer allows it. "
             "If your employer offers a **401(k) match**, enrolling is the most automatic way to start."),
        card("Your savings rate", "Your **savings rate** is the share of income you save. The SalaryStrat score aims for 20%. If that is too much today, start at 5% and "
             "raise it by 1% every few months or with each raise. Small steps people keep beat big plans people drop."),
    ], [
        mc("What does 'pay yourself first' mean?", ["Spend on wants before bills", "Move savings out as soon as you are paid", "Pay off the smallest debt first"], 1,
           "Savings come out first, automatically, and you spend the rest."),
        num("You earn $5,000 a month in take-home pay and want a 20% savings rate. How much do you save each month?", 1000, "20% × 5,000 = $1,000.", 0, "$"),
        tf("Raising your savings rate by 1% with each raise can make saving painless.", True, "You never feel a pay cut, because the extra savings come out of money you did not yet rely on."),
    ], [("Thaler & Benartzi (2004): Save More Tomorrow", "https://doi.org/10.1086/380085"), ("CFPB: Automate your savings", "https://www.consumerfinance.gov/consumer-tools/")],
        ("savings_rate", "employer_match")),

    lesson("tracking", "Tracking spending without hating it", 4, [
        card("Look back, then plan", "Start with **three months of bank and card statements**. Sort each charge into needs and wants. Most people find a few surprises: "
             "forgotten subscriptions, food delivery, and one-off costs that happen every year."),
        card("Fixed, flexible and sinking funds", "**Fixed** costs stay the same each month (rent, insurance). **Flexible** costs change (groceries, fun). "
             "Some bills arrive once a year, like car repairs, gifts and annual insurance. A **sinking fund** saves a little each month for them. "
             "A $1,200 yearly bill is just $100 a month."),
        card("Lifestyle creep", "When income rises, spending quietly rises too. That is **lifestyle creep**. A simple defense is to decide ahead of time where half of every raise goes "
             "(for example, to savings and debt) before it reaches your checking account."),
    ], [
        num("A yearly insurance bill is $1,200. How much should a sinking fund set aside each month?", 100, "1,200 ÷ 12 = $100.", 0, "$"),
        mc("Rent is the same each month. What type of cost is it?", ["Fixed", "Flexible", "A sinking fund"], 0, "Costs that stay the same are fixed."),
        tf("Lifestyle creep means your spending grows when your income grows.", True, "It is common and easy to miss. Deciding where raises go in advance keeps it in check."),
    ], [("CFPB: tracking spending", "https://www.consumerfinance.gov/consumer-tools/"), ("Thaler (1999): Mental accounting matters, Journal of Behavioral Decision Making", "")],
        ("fixed_flexible", "needs_wants")),

    lesson("goals", "Setting goals you will reach", 3, [
        card("Make goals specific", "'Save more' is a wish. **'$6,000 emergency fund by next June'** is a goal. Add an amount, a date and a monthly number: $6,000 in 12 months "
             "is **$500 a month**."),
        card("Rank them", "Money has limits, so rank goals. A common order is: a starter cushion, the full employer match, high-interest debt, the full emergency fund, "
             "then long-term investing. The **Next Dollar** page ranks them for your own numbers."),
        card("Mix short and long", "Keep something fun in the plan. A trip or a gift you save for in cash is a win that keeps you going on the long goals."),
    ], [
        num("You want $6,000 in 12 months. How much should you save each month?", 500, "6,000 ÷ 12 = $500.", 0, "$"),
        mc("Which is a good goal?", ["Be better with money", "$3,000 for car repairs by June 30", "Save when I can"], 1, "It has an amount, a purpose and a date."),
        tf("It is usually wise to capture a full employer match before paying extra on a low-rate loan.", True, "A match is an instant return that is hard to beat anywhere else."),
    ], [("CFPB: setting financial goals", "https://www.consumerfinance.gov/consumer-tools/")], ("next_dollar", "employer_match", "emergency_fund")),
], checked="December 2026")
