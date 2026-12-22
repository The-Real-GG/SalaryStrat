"""Unit 11: income, careers and bringing it all together."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("career", "Career, Income & Your Plan", "Raise your income, understand pay and side income, and pull it all together.", "🚀", "gold", [
    lesson("negotiating", "Negotiating pay", 4, [
        card("Why it pays", "Your starting salary is the base for every future raise. A **5% higher** start on a **$70,000** offer is **$73,500**, and that gap grows when later raises are a percentage of it. "
             "Over a career it can add up to **six figures**."),
        card("How to prepare", "Research the market with salary surveys and job postings. Know your **walk-away number**. Wait for the offer, then ask politely and with evidence: "
             "*'Based on the market for this role and my experience, I was hoping for $X.'* Silence after you ask is normal. Let them respond."),
        card("Look at the whole package", "Compare **total compensation**: salary, bonus, **401(k) match**, health premiums, vacation, equity, remote work and training budgets. "
             "If salary is fixed, ask for a sign-on bonus, an earlier review or more time off."),
    ], [
        num("A $70,000 offer is raised 5%. What is the new salary in dollars?", 73500, "70,000 × 1.05 = $73,500.", 0, "$"),
        tf("You should accept the first offer so as not to seem greedy.", False, "Employers expect to negotiate, and a polite, informed ask rarely costs you the offer."),
        mc("Which item belongs in total compensation?", ["Employer 401(k) match", "Your commute playlist", "The office coffee"], 0, "A match is real money in your pocket."),
    ], [("Consumer Financial Protection Bureau: Your money, your goals", "https://www.consumerfinance.gov/consumer-tools/"), ("US Bureau of Labor Statistics: Occupational Outlook Handbook", "https://www.bls.gov/ooh/")],
        ("employer_match", "gross_income")),

    lesson("equity_benefits", "Bonuses, stock pay and workplace benefits", 5, [
        card("Bonuses and withholding", "Bonuses are taxed as income. Employers often **withhold a flat 22%** of a bonus for federal income tax. Your actual tax is settled when you file, so a bonus is not 'taxed more'. "
             "Plan it: send part to your goals before you can spend it."),
        card("Stock compensation", "**RSUs** (restricted stock units) are taxed as ordinary income when they **vest**. **ESPPs** let you buy company stock at a discount. **Stock options** let you buy at a set price. "
             "All of these can tie your pay and your savings to **one company**, which is concentration. Many people sell shares as they vest and diversify."),
        card("Use every benefit", "Check for the **401(k) match**, an **HSA**, a **dependent care FSA**, commuter benefits, tuition help and free counseling. Open enrollment is your yearly chance to choose."),
    ], [
        mc("RSUs are generally taxed as ordinary income when:", ["They are granted", "They vest", "You retire"], 1, "Vesting is when you receive the shares, so that is when they count as income."),
        tf("Many people reduce risk by selling company stock as it vests and investing broadly.", True, "It limits concentration in the company that also pays your salary."),
        mc("Why can a bonus look 'taxed more'?", ["Withholding on bonuses is often a flat rate, but your tax is settled at filing", "Bonuses have their own higher tax law", "It is a penalty"], 0, "Withholding is not the final tax. It is an estimate."),
    ], [("IRS: Publication 15 (supplemental wage withholding)", "https://www.irs.gov/publications/p15"), ("IRS: Topic 427, stock options", "https://www.irs.gov/taxtopics/tc427")],
        ("concentration", "hsa", "fsa", "employer_match")),

    lesson("self_employed", "Side income and self-employment taxes", 5, [
        card("You become the employer", "Money from freelancing or a side business is **self-employment income**. No one withholds tax, so you pay **self-employment tax** of **15.3%** (12.4% Social Security plus 2.9% Medicare) "
             "on 92.35% of your net profit, plus income tax. The Social Security part stops above **$184,500** of earnings in 2026."),
        card("A worked example", "You earn **$50,000** net profit. 92.35% of it is **$46,175**. At 15.3% the self-employment tax is about **$7,065**. You can deduct **half** of it (about **$3,532**) when working out income tax."),
        card("Pay as you go", "Most self-employed people pay **quarterly estimated taxes** (Form 1040-ES) to avoid penalties. Set aside **25% to 30%** of every payment into a separate savings account. "
             "Track expenses, since business costs reduce profit. Retirement options such as a **Solo 401(k)** or **SEP IRA** can shelter a lot. Talk to a tax pro in your first year."),
    ], [
        num("You have $50,000 of net self-employment profit. About how many dollars is the self-employment tax? (15.3% of 92.35% of profit.)", 7065, "50,000 × 0.9235 × 0.153 ≈ $7,065.", 5, "$"),
        mc("What is a sensible habit for freelance income?", ["Spend it all and pay later", "Set aside a share for taxes in a separate account", "Skip quarterly payments"], 1, "Nobody withholds for you, so you set money aside."),
        tf("Self-employed people pay both the employee and employer halves of Social Security and Medicare.", True, "That is why the self-employment tax rate is 15.3%."),
    ], [("IRS: Self-employment tax", "https://www.irs.gov/businesses/small-businesses-self-employed/self-employment-tax-social-security-and-medicare-taxes"),
        ("IRS: Estimated taxes", "https://www.irs.gov/businesses/small-businesses-self-employed/estimated-taxes")], ("marginal_rate",)),

    lesson("your_plan", "Your money plan, start to finish", 6, [
        card("The whole path", "You now have every piece. **1.** Know your numbers (net worth, surplus). **2.** Starter emergency fund. **3.** Full 401(k) match. **4.** Pay off expensive debt. "
             "**5.** Full emergency fund. **6.** HSA and IRA. **7.** More in the 401(k) and a simple, diversified portfolio. **8.** Protect: insurance and a will."),
        card("Use your numbers", "The **Dashboard** shows your score and what costs you the most points. **Next Dollar** ranks your next steps. **Forecast** shows a range of futures. Come back every quarter."),
        card("Keep it simple", "You do not need to be perfect. Automate saving, keep costs low, stay diversified and avoid big mistakes. The people who do this for decades usually do well. Complete this lesson and you have finished the Roadmap."),
    ], [
        order("Put these in the order most people should tackle them.",
              ["Know your numbers", "Starter emergency fund", "Full employer match", "Pay off high-interest debt", "Invest for the long term"],
              "A solid base first, then free money, then expensive debt, then long-term investing."),
        mc("Which SalaryStrat page ranks your next savings dollar?", ["Next Dollar", "Account", "Learn"], 0, "The Next Dollar page lays it out with your own numbers."),
        tf("Doing the basics consistently beats a perfect plan you never follow.", True, "Consistency and low costs matter most over decades."),
    ], [("CFPB: Financial well-being resources", "https://www.consumerfinance.gov/consumer-tools/financial-well-being/"), ("Investor.gov: Introduction to investing", "https://www.investor.gov/introduction-investing")],
        ("next_dollar", "financial_health_score", "monte_carlo")),
], checked="December 2026")
