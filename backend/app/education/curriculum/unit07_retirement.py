"""Unit 7: retirement accounts and planning. Limits are for 2026 unless noted (IRS Notice 2025-67; 2027 limits from IR-2026-136)."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("retirement", "Retirement Accounts & Planning", "401(k)s, IRAs, HSAs, how much is enough, and Social Security.", "🏖️", "gold", [
    lesson("k401_match", "The 401(k) and the employer match", 5, [
        card("What it is", "A **401(k)** (or 403(b), 457 or TSP at some employers) is a retirement account at work. You choose a percentage of pay to put in, and it is invested for you in funds you pick. "
             "The 2026 limit is **$24,500**. People 50 or older can add **$8,000**, and ages 60 to 63 can add **$11,250**. The 2027 limit is $25,500."),
        card("The match is free money", "Many employers **match** part of what you put in. A common formula is 50% of your pay put in, up to 6% of pay. On a **$60,000** salary, 6% is **$3,600**. "
             "Put that in and your employer adds **$1,800**, an immediate 50% return. Always capture the full match first."),
        card("Watch for the fine print", "Some matches **vest** over time, which means you keep them only after staying a number of years. Compare the fund choices: look for low **expense ratios** "
             "and a target-date or broad index fund. Many plans also offer a **Roth 401(k)**."),
    ], [
        num("Your salary is $60,000 and your employer matches 50% of the first 6% of pay you contribute. How many dollars of match can you earn per year?", 1800, "6% of 60,000 is $3,600. 50% of that is $1,800.", 0, "$"),
        mc("Why should you get the full match before most other goals?", ["It is an instant return on your money", "It is required by law", "It lowers your credit score"], 0, "A 50% match is an immediate 50% return."),
        tf("The 2026 401(k) employee contribution limit is $24,500.", True, "The IRS set it at $24,500 for 2026, up from $23,500."),
    ], [("IRS: 401(k) limit increases to $24,500 for 2026", "https://www.irs.gov/newsroom/401k-limit-increases-to-24500-for-2026-ira-limit-increases-to-7500"),
        ("IRS: 401(k) limit increases to $25,500 for 2027", "https://www.irs.gov/newsroom/401k-limit-increases-to-25500-for-2027-ira-limit-remains-7500")],
        ("workplace_plan", "employer_match", "match_limit", "contribution_limit")),

    lesson("ira_basics", "Traditional and Roth IRAs", 5, [
        card("Your own account", "An **IRA** is a retirement account you open yourself at a brokerage. For 2026 the limit is **$7,500**, or **$8,600** if you are 50 or older. The limit is for all your IRAs together. "
             "You need **earned income** at least equal to what you contribute."),
        card("Roth income limits", "You can contribute fully to a **Roth IRA** if your modified adjusted gross income is under **$153,000** (single) or **$242,000** (married filing jointly) in 2026. "
             "It phases out up to **$168,000** and **$252,000**. Above that, some people use the **backdoor Roth** steps. These have extra tax rules, so get advice the first time."),
        card("Flexibility", "You can take out the money you **contributed** to a Roth IRA at any time without tax or penalty. **Earnings** are tax-free after age 59½ and after the account has been open "
             "five years (the **five-year rule**). Withdrawing earnings early usually triggers tax and a **10% penalty**."),
    ], [
        num("What is the 2026 IRA contribution limit for someone under 50, in dollars?", 7500, "The IRS set it at $7,500 for 2026.", 0, "$"),
        mc("You contribute $5,000 to a Roth IRA and need money early. What can you take out freely?", ["Only earnings", "Your $5,000 of contributions", "Nothing"], 1, "Roth contributions can come out any time without tax or penalty."),
        tf("A single filer earning $200,000 can contribute directly to a Roth IRA in 2026.", False, "Direct contributions phase out at $168,000 for single filers."),
    ], [("IRS: 2026 retirement plan limits", "https://www.irs.gov/newsroom/401k-limit-increases-to-24500-for-2026-ira-limit-increases-to-7500"),
        ("Vanguard: Roth IRA income limits", "https://investor.vanguard.com/ira/roth-ira-income-limits"), ("IRS: Publication 590-A", "https://www.irs.gov/publications/p590a")],
        ("ira", "roth_traditional", "backdoor_roth", "five_year_rule")),

    lesson("hsa", "The HSA: the triple tax break", 4, [
        card("Who qualifies", "A **Health Savings Account (HSA)** is open to people on a **high-deductible health plan**. For 2026 you can put in **$4,400** (self-only) or **$8,750** (family), "
             "plus **$1,000** if you are 55 or older."),
        card("Three tax breaks", "Money goes in **pre-tax**. It grows **tax-free**. It comes out **tax-free for medical costs**. No other account does all three. "
             "Many people pay current medical bills from cash and let the HSA grow, investing it like a retirement account."),
        card("After 65", "At 65 you can take HSA money out for anything. Non-medical withdrawals are taxed like a traditional IRA, with no penalty. Keep receipts for medical costs you paid yourself: "
             "you may reimburse yourself later, tax-free."),
    ], [
        num("For 2026, what is the self-only HSA contribution limit, in dollars?", 4400, "The IRS set it at $4,400 for self-only coverage.", 0, "$"),
        mc("What makes the HSA special?", ["Tax break going in, tax-free growth, tax-free medical withdrawals", "No contribution limit", "It is free of all fees"], 0, "The 'triple tax advantage'."),
        tf("You need a high-deductible health plan to contribute to an HSA.", True, "An HSA requires HSA-eligible high-deductible coverage."),
    ], [("IRS: Publication 969 (HSAs)", "https://www.irs.gov/publications/p969"), ("TIAA: 2026 contribution and benefit limits", "https://www.tiaa.org/public/consultants/colalimits")],
        ("hsa", "fsa", "pre_tax_contribution")),

    lesson("how_much_retire", "How much is enough?", 5, [
        card("Think in spending", "Retirement needs depend on what you will spend. Start with a yearly figure in **today's dollars**. Then estimate how much of it comes from other sources like Social Security, "
             "and how much your savings must cover."),
        card("The 4% rule", "A well-known guideline says you can withdraw about **4%** of your starting portfolio in year one, then raise it with inflation, and have a good chance of lasting 30 years. "
             "It means a nest egg of about **25 times** your yearly need. To cover **$60,000** a year from savings, you need about **$1,500,000**. A **$1 million** portfolio supports about **$40,000**."),
        card("It is a guide, not a promise", "The 4% rule came from studies of US history (Bengen 1994; the Trinity study, 1998). Markets, how long you live and when you retire all change the answer. "
             "That is why SalaryStrat's **Forecast** page shows a range of outcomes instead of one number."),
    ], [
        num("You want $60,000 a year from your savings. About how large a nest egg does the 4% rule suggest, in dollars?", 1500000, "60,000 ÷ 0.04 = $1,500,000.", 0, "$"),
        num("A $1,000,000 portfolio supports about how much a year at a 4% withdrawal rate?", 40000, "1,000,000 × 0.04 = $40,000.", 0, "$"),
        tf("The 4% rule guarantees your money will last.", False, "It is a historical guideline. Results depend on markets and timing."),
    ], [("Bengen (1994): Determining withdrawal rates using historical data, Journal of Financial Planning", ""),
        ("Cooley, Hubbard & Walz (1998): Retirement savings: choosing a withdrawal rate that is sustainable, AAII Journal", ""),
        ("Investor.gov: Retirement planning tools", "https://www.investor.gov/financial-tools-calculators/calculators")],
        ("nest_egg", "safe_withdrawal_rate", "monte_carlo")),

    lesson("social_security", "Social Security: when to claim", 5, [
        card("How it works", "You and your employer pay **Social Security payroll tax** (6.2% each) on wages up to a limit, **$184,500** in 2026. You earn credits for 40 quarters, or about ten years of work. "
             "Your benefit is based on your highest 35 years of earnings."),
        card("Claiming age matters", "Your **full retirement age** is **67** if you were born in 1960 or later. You can claim as early as **62**, but your monthly check is then about **30% lower** for life. "
             "Each year you wait past 67, up to **70**, adds about **8%**. At 70 the check is **124%** of the full amount."),
        card("Plan with caution", "The Social Security trustees have warned that without changes by Congress, benefits could be reduced in the 2030s. Many planners suggest using your benefit statement "
             "at **ssa.gov/myaccount** and using a cautious estimate. Social Security is only one leg of income, so save for the rest."),
    ], [
        mc("What is the full retirement age for someone born in 1965?", ["65", "66", "67"], 2, "It is 67 for everyone born in 1960 or later."),
        num("If you claim at 62 with a full retirement age of 67, your benefit is cut by about what percent?", 30, "Claiming five years early reduces the benefit by about 30%.", 0, "%"),
        tf("Waiting from 67 to 70 raises your monthly benefit by about 24%.", True, "It adds about 8% per year for three years."),
    ], [("SSA: Benefit reduction for early retirement", "https://www.ssa.gov/benefits/retirement/planner/agereduction.html"), ("SSA: Contribution and benefit base", "https://www.ssa.gov/oact/cola/cbb.html")],
        ("inflation",)),

    lesson("job_changes", "Changing jobs, rollovers and early withdrawals", 4, [
        card("Don't cash out", "When you leave a job, you can leave the 401(k) there, **roll it into your new plan**, or **roll it into an IRA**. A direct rollover has no tax. "
             "Cashing out before **age 59½** usually means income tax plus a **10% early-withdrawal penalty**, and you lose years of growth."),
        card("Required withdrawals", "Traditional accounts eventually require **minimum withdrawals** (RMDs), starting at **age 73** for most people today and **75** for those born in 1960 or later. "
             "Roth IRAs have no RMDs for the original owner. Missing an RMD can bring a steep penalty."),
        card("Special cases", "There are exceptions to the penalty, such as some medical costs, disability or a first-home purchase from an IRA up to a limit. They are narrow, "
             "so check the rules before relying on one."),
    ], [
        mc("You change jobs and have $40,000 in your old 401(k). What is the best default?", ["Cash it out", "Roll it to an IRA or your new plan", "Spend it on debt"], 1, "A rollover avoids tax and penalty and keeps the money growing."),
        tf("A 10% penalty usually applies to taking money from a 401(k) before age 59½.", True, "There are exceptions, but it is the usual rule."),
        mc("Which account has no required minimum withdrawals for the original owner?", ["Traditional IRA", "Roth IRA", "Traditional 401(k)"], 1, "Roth IRAs do not require withdrawals during the owner's life."),
    ], [("IRS: Rollovers of retirement plan and IRA distributions", "https://www.irs.gov/retirement-plans/plan-participant-employee/rollovers-of-retirement-plan-and-ira-distributions"),
        ("IRS: Retirement plans FAQs on RMDs", "https://www.irs.gov/retirement-plans/retirement-plan-and-ira-required-minimum-distributions-faqs")],
        ("workplace_plan", "ira", "other_retirement_accounts")),
], checked="December 2026")
