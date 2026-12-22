"""Unit 8: investing basics."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("investing", "Investing, Simply", "Stocks, bonds, index funds, costs, risk and a plan you can follow.", "📈", "teal", [
    lesson("stocks_bonds", "Stocks, bonds and why both exist", 5, [
        card("Owner or lender", "A **stock** is a small piece of ownership in a company. If the company grows, your share can grow, and many pay a **dividend**. A **bond** is a loan to a company or government "
             "that pays interest and returns your money at the end. Stocks have historically earned more, with bigger swings. Bonds are usually steadier."),
        card("Big swings are normal", "In 2008, US stocks fell about **37%** in a single year. Over long periods they recovered, but anyone who sold at the bottom locked in a loss. "
             "Stocks are for money you will not need for five years or more."),
        card("Funds do the work", "Instead of picking single stocks, most people buy **funds**, which hold hundreds or thousands of investments at once. The next lessons cover how to choose them."),
    ], [
        mc("What is a bond?", ["A piece of company ownership", "A loan that pays interest", "A savings account"], 1, "A bond is a loan to a company or government."),
        tf("Stocks usually have bigger short-term swings than bonds.", True, "Stocks usually earn more over long periods but with larger drops."),
        mc("Money you will need in two years is best kept:", ["Mostly in stocks", "In safer places such as savings, CDs or short Treasuries", "In one hot stock"], 1, "A short time frame means a big drop might not have time to recover."),
    ], [("Investor.gov: Introduction to investing", "https://www.investor.gov/introduction-investing"), ("NYU Stern (Damodaran): Historical returns on stocks, bonds and bills", "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html")],
        ("stocks_bonds", "volatility", "expected_return")),

    lesson("index_funds", "Funds, ETFs and index funds", 5, [
        card("Types of funds", "A **mutual fund** pools money from many people. An **ETF** is a fund that trades on an exchange like a stock. An **index fund** (mutual fund or ETF) simply follows a market index, "
             "such as the S&P 500, without a manager picking stocks. A **target-date fund** adjusts its mix as you near retirement."),
        card("Why index funds win so often", "Active managers try to beat the market, but costs get in the way. In S&P's yearly SPIVA scoreboard, **79%** of US large-cap active funds trailed the S&P 500 in 2025, "
             "and over the 15 years ending 2025 there was **no category** where most active managers beat their benchmark. Past results do not guarantee the future."),
        card("Fees compound too", "The **expense ratio** is the yearly fee as a percentage of your money. If $10,000 grows at 7% before costs for 30 years: with a **1%** fee it ends near **$57,400**. "
             "With a **0.05%** fee it ends near **$75,100**. That fee gap costs over **$17,000**."),
    ], [
        mc("What does an index fund do?", ["Tries to beat the market by picking winners", "Follows a market index at low cost", "Guarantees a return"], 1, "It tracks an index, and it generally charges less."),
        num("$10,000 grows at 7% before costs for 30 years. With a 1% fee it ends near $57,400. With a 0.05% fee, about how many dollars does it end with?", 75100, "At 6.95% net for 30 years: 10,000 × 1.0695³⁰ ≈ $75,063.", 300, "$"),
        tf("A lower expense ratio keeps more of your return.", True, "Costs are taken from your return every year, so they compound against you."),
    ], [("S&P Dow Jones Indices: SPIVA research", "https://www.spglobal.com/spdji/en/research-insights/spiva"), ("Investor.gov: Mutual fund fees and expenses", "https://www.investor.gov/introduction-investing/investing-basics/glossary/mutual-fund-fees-and-expenses")],
        ("fund_types", "expense_ratio", "diversification")),

    lesson("diversification", "Diversification and asset allocation", 5, [
        card("Do not bet on one thing", "**Diversification** means spreading money across many investments so one failure does not sink you. A single stock can fall to zero. A fund of hundreds of companies cannot do so "
             "in practice. Holding too much in one company, such as your employer, is called **concentration**."),
        card("Your mix", "**Asset allocation** is how you divide money between stocks, bonds and cash. It matters more for your results than which individual stock you pick. "
             "One classic rule of thumb is a stock share of **110 minus your age**, so a 30-year-old would hold about **80%** stocks. It is a rough start, not a law."),
        card("Willing and able", "**Risk tolerance** is how much loss you can stomach. **Risk capacity** is how much loss your finances can survive. Use the lower of the two. "
             "A steady job and a large emergency fund increase capacity. A shaky job and short goals decrease it."),
    ], [
        num("Using the '110 minus age' rule of thumb, what stock percentage does a 30-year-old hold?", 80, "110 − 30 = 80%.", 0, "%"),
        mc("Which is the most concentrated position?", ["A broad index fund", "Half your savings in your employer's stock", "A target-date fund"], 1, "A large share in one company is concentration."),
        tf("If your risk tolerance is high but your job is unstable, you should use the lower level of risk.", True, "Capacity to absorb a loss limits how much risk is wise."),
    ], [("Investor.gov: Asset allocation", "https://www.investor.gov/introduction-investing/investing-basics/glossary/asset-allocation"), ("Bogleheads wiki: Asset allocation", "https://www.bogleheads.org/wiki/Asset_allocation")],
        ("asset_allocation", "diversification", "concentration", "risk_tolerance")),

    lesson("risk_time", "Risk, loss and time", 5, [
        card("Losses are lopsided", "A loss needs a bigger gain to recover. After a **20%** loss, you need **25%** to break even. After a **50%** loss, you need **100%**. "
             "This is why large drops are so costly, and why steadier portfolios can finish ahead."),
        card("Time smooths the ride", "Over one year, stocks can fall hard. Over 20 years, US stocks have historically produced positive results in nearly all periods. That is **history**, not a promise. "
             "Matching your investments to when you need the money is the best protection."),
        card("See the range", "No one knows the future, so plan for a **range**. The Forecast page runs thousands of possible paths to show a typical, a poor and a good case. "
             "Plan so that even the poor case is livable."),
    ], [
        num("After a 20% loss, how large a gain, in percent, do you need to get back to even?", 25, "A $100 holding falls to $80. To get back to $100 it must rise $20, which is 25% of $80.", 0, "%"),
        tf("A 50% loss needs a 100% gain to recover.", True, "$100 becomes $50, and $50 must double to return to $100."),
        mc("What is the best protection against a market drop?", ["Guessing when to sell", "Matching investments to when you need the money", "Buying more of the winning stock"], 1, "Money needed soon should not be in stocks."),
    ], [("Investor.gov: Risk", "https://www.investor.gov/introduction-investing"), ("NYU Stern (Damodaran): Historical returns", "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html")],
        ("volatility", "monte_carlo", "percentile")),

    lesson("rebalance_dca", "Rebalancing, dollar-cost averaging and staying put", 5, [
        card("Rebalancing", "Over time, winners grow and your mix drifts. **Rebalancing** sells a little of what grew and buys what lagged, to return to your target. Many people do it **once a year** "
             "or when a holding drifts about five percentage points. Using new contributions to rebalance avoids selling."),
        card("Dollar-cost averaging", "**Dollar-cost averaging** means investing the same amount on a schedule, like each paycheck. It is the natural way most people invest. If you already have a lump sum, "
             "Vanguard's research found that investing it all at once beat spreading it out about **two-thirds of the time**, because markets tend to rise. Spreading it can still help you sleep."),
        card("Do nothing, on purpose", "The biggest mistakes are reacting to headlines and chasing last year's winner. Write down a plan, automate it and check in on a schedule, not every time the market moves."),
    ], [
        mc("What is rebalancing?", ["Moving all money to cash", "Returning your mix to its target", "Picking new stocks"], 1, "It restores your chosen stock/bond mix."),
        tf("Investing the same amount every paycheck is a form of dollar-cost averaging.", True, "Regular, equal investments are dollar-cost averaging."),
        mc("Markets fall 15% and headlines are scary. What does a good plan say?", ["Sell everything", "Follow the plan you wrote when you were calm", "Double your risk"], 1, "Rules written in advance protect you from panic."),
    ], [("Vanguard (2012): Dollar-cost averaging just means taking risk later", "https://www.vanguard.com/"), ("Bogleheads wiki: Rebalancing", "https://www.bogleheads.org/wiki/Rebalancing")],
        ("rebalancing", "asset_allocation")),

    lesson("investing_plan", "Putting it together: a simple plan", 6, [
        card("An order that works", "A popular order for each extra dollar: (1) a **starter emergency fund**, (2) the **full 401(k) match**, (3) **high-interest debt**, (4) an **HSA** if eligible, "
             "(5) a **Roth or traditional IRA**, (6) more in the **401(k)**, (7) a **taxable brokerage account**. The **Next Dollar** page lays this out with your own numbers."),
        card("A simple portfolio", "Many people hold **one target-date fund**, or two or three index funds: a broad **US stock** fund, an **international stock** fund and a **bond** fund. "
             "That gives wide diversification for a tiny fee and almost no upkeep."),
        card("Your safety nets", "Brokerage accounts at **SIPC** members are protected up to **$500,000** (including $250,000 for cash) if the **firm** fails. This is **not** protection against market losses. "
             "Check that your broker is a SIPC member at sipc.org."),
    ], [
        order("Put these in the usual order for extra savings, first to last.",
              ["Starter emergency fund", "Full employer match", "High-interest debt", "IRA", "Taxable brokerage account"],
              "Cash first, then the free match, then expensive debt, then tax-advantaged accounts, then taxable investing."),
        mc("What does SIPC protect against?", ["Market losses", "A broker failing and assets missing", "Bad advice"], 1, "SIPC covers missing assets when a firm fails. It does not cover investment losses."),
        tf("A single target-date fund can be a complete portfolio.", True, "It holds a diversified mix and adjusts over time."),
    ], [("SIPC: What SIPC protects", "https://www.sipc.org/for-investors/what-sipc-protects"), ("Bogleheads wiki: Three-fund portfolio", "https://www.bogleheads.org/wiki/Three-fund_portfolio")],
        ("next_dollar", "asset_allocation", "taxable_account")),
], checked="December 2026")
