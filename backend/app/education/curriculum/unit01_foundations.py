"""Unit 1: the ideas everything else builds on."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("foundations", "Money Foundations", "Pay, net worth, inflation and growth: the four ideas behind every other lesson.", "🌱", "teal", [
    lesson("paycheck", "Your paycheck, decoded", 4, [
        card("Gross is not what you get", "Your **gross pay** is the number in your job offer. Your **take-home pay** is what lands in your bank account. "
             "In between, money leaves in two ways: **taxes** and **deductions**."),
        card("What comes out", "Most US paychecks lose **Social Security (6.2%)** and **Medicare (1.45%)**, which together are 7.65%, plus federal income tax "
             "and often state tax. Some deductions happen *before* income tax, like a 401(k) or health premium. Those lower your taxable pay."),
        card("A worked example", "Gross pay is **$5,000** a month. Social Security and Medicare take 7.65%, which is **$382.50**. "
             "You also put $300 in a 401(k) and pay $150 for health insurance. Income tax is then worked out on a smaller number, so "
             "saving into a 401(k) costs you less than $300 of take-home pay."),
    ], [
        mc("Which number is your take-home pay?", ["The salary in your job offer", "What is left after taxes and deductions", "Your pay before the 401(k) match"], 1,
           "Take-home (net) pay is what is left after taxes and deductions. The salary in an offer is gross pay."),
        num("Social Security and Medicare together take 7.65% of pay. How many dollars is that on $5,000 of gross pay?", 382.5,
            "5,000 × 0.0765 = $382.50.", 0.5, "$"),
        order("Put these in the order they happen on a pay stub, first to last.",
              ["Gross pay", "Deductions taken before income tax (401(k), health premium)", "Taxes", "Take-home pay"],
              "You start with gross pay, pre-tax deductions shrink the taxable amount, taxes are taken, and what remains is take-home pay."),
    ], [("IRS: Publication 15 (Employer's Tax Guide)", "https://www.irs.gov/publications/p15"),
        ("Social Security Administration: contribution and benefit base", "https://www.ssa.gov/oact/cola/cbb.html")],
        ("gross_income", "take_home_pay", "pre_tax_contribution")),

    lesson("net_worth", "Net worth: your scoreboard", 3, [
        card("The simplest financial number", "**Net worth = what you own − what you owe.** What you own are your **assets**: savings, investments, retirement accounts, "
             "a home or a car. What you owe are your **debts**: cards, loans, a mortgage."),
        card("Why it beats income", "Income tells you how much comes in. Net worth tells you what you kept. Two people can earn the same and have very different net worth. "
             "It is fine, and common, for it to be negative early in life, for example with student loans."),
        card("How to use it", "Work it out **once a quarter**, not every day. You want the trend to go up over time. The fastest levers are saving more, paying down "
             "debt that costs more than your investments earn, and not letting spending creep up with each raise."),
    ], [
        num("You own $60,000 in assets and owe $45,000. What is your net worth?", 15000, "60,000 − 45,000 = $15,000.", 0, "$"),
        tf("A person with a high income always has a high net worth.", False,
           "Net worth depends on what is kept, not on what is earned. High earners who spend most of it can have a low or even negative net worth."),
        mc("Which change raises net worth?", ["Taking a loan to buy something that loses value", "Paying down a credit card with cash from savings that earn less than the card charges",
                                              "Leaving savings where they earn nothing"], 1,
           "Paying a 24% card with savings that earn 4% saves more than the savings earn. Your net worth ends higher than if you had kept both."),
    ], [("Consumer Financial Protection Bureau: financial well-being tools", "https://www.consumerfinance.gov/consumer-tools/financial-well-being/")],
        ("net_worth", "assets", "debt")),

    lesson("inflation", "Inflation: the quiet cost", 4, [
        card("Prices drift up", "**Inflation** is the average rise in prices over time. Because of it, a dollar buys a little less each year. "
             "The US Bureau of Labor Statistics measures it with the Consumer Price Index (CPI)."),
        card("Why it matters for savers", "If your savings earn 1% and prices rise 3%, you are losing about 2% of buying power each year, even though your balance goes up. "
             "Money you will need in many years has to grow faster than inflation."),
        card("A worked example", "At 3% inflation, something that costs **$100** today costs about **$181** in 20 years. Put the other way, **$100** in 20 years buys what "
             "about **$55** buys today. This is why the Forecast page can show results in *today's dollars*."),
    ], [
        tf("If your savings balance goes up, you always have more buying power.", False,
           "If prices rise faster than your balance, you can have more dollars but be able to buy less."),
        num("At 3% inflation for 20 years, about how many of today's dollars does $100 in 20 years equal?", 55, "100 ÷ 1.03²⁰ ≈ $55.37, so about $55.", 2, "$"),
        mc("Your savings earn 1% a year and inflation is 3%. Roughly what is your real return?", ["+4%", "About −2%", "+1%"], 1,
           "Real return is about the interest rate minus inflation: 1% − 3% ≈ −2%."),
    ], [("US Bureau of Labor Statistics: Consumer Price Index", "https://www.bls.gov/cpi/")], ("inflation", "real_dollars")),

    lesson("compound", "Compound growth and the Rule of 72", 5, [
        card("Interest on interest", "With **compound growth**, your earnings also start earning. The curve is slow at first and then bends upward. "
             "The biggest ingredient is **time**, more than the size of your deposits."),
        card("A worked example", "**$10,000** growing at 7% a year becomes about **$76,000** in 30 years. At 6% it becomes about **$57,000**. "
             "One percentage point is a gap of nearly $19,000. Saving **$300 a month** at 7% for 30 years grows to about **$366,000**, "
             "even though you only paid in $108,000."),
        card("The Rule of 72", "A quick way to estimate doubling time: divide **72 by the yearly rate**. At 8%, money doubles in about 9 years (72 ÷ 8). "
             "At 6%, about 12 years. It also works for debt: a balance at 24% doubles in about 3 years if you pay nothing."),
    ], [
        num("Using the Rule of 72, about how many years does money take to double at 6% a year?", 12, "72 ÷ 6 = 12 years.", 0, "years"),
        mc("What helps compound growth the most?", ["A large first deposit and then nothing", "Time: starting early and staying invested", "Checking the balance every day"], 1,
           "Growth builds on itself, so more years matter more than almost anything else."),
        tf("Saving $300 a month for 30 years at 7% grows to far more than the $108,000 you put in.", True,
           "It grows to about $366,000. Most of that is growth on growth."),
    ], [("Investor.gov: compound interest calculator", "https://www.investor.gov/financial-tools-calculators/calculators/compound-interest-calculator")],
        ("compound_growth", "apy", "inflation")),

    lesson("behavior", "Why smart people make money mistakes", 4, [
        card("Your brain was not built for this", "Most money mistakes are not about math. People tend to favor **now over later** (present bias), feel a loss about twice as "
             "strongly as a gain of the same size (**loss aversion**), and copy the crowd. Knowing this makes you harder to fool, including by yourself."),
        card("Design beats willpower", "Researchers Richard Thaler and Shlomo Benartzi built a plan called **Save More Tomorrow**. Workers agreed in advance to raise their savings "
             "rate with each future raise. Savings rates rose strongly, because the plan made the good choice automatic."),
        card("Your toolkit", "**Automate** savings on payday. **Wait 24 hours** before a big purchase. **Write down a rule** for your investments before markets get scary. "
             "Decide when you are calm, and follow the rule when you are not."),
    ], [
        mc("What is loss aversion?", ["Avoiding all risk", "Feeling losses more strongly than equal gains", "Expecting prices to fall"], 1,
           "Losses tend to hurt about twice as much as equal gains please, which is why people sell in a panic."),
        tf("Relying on willpower alone is the most reliable way to save.", False,
           "Automatic transfers and defaults work better because they do not depend on how you feel that day."),
        mc("Which is the best example of a good money system?", ["Moving savings by hand when you remember", "A transfer to savings that runs the day you are paid", "Saving whatever is left at month end"], 1,
           "Paying yourself first, automatically, takes the decision out of the moment."),
    ], [("Thaler & Benartzi (2004): Save More Tomorrow, Journal of Political Economy", "https://doi.org/10.1086/380085"),
        ("Kahneman & Tversky (1979): Prospect Theory, Econometrica", "")], ("risk_tolerance",)),
], checked="December 2026")
