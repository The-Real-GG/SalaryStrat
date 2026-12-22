"""Unit 6: how US federal income tax works, and the choices that shrink it. Figures are for tax year 2026 (IRS Rev. Proc. 2025-32)."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("taxes", "Taxes, Demystified", "Brackets, deductions, withholding and investment taxes, with 2026 numbers.", "🧮", "teal", [
    lesson("how_tax_works", "How income tax brackets really work", 5, [
        card("Marginal, not all-or-nothing", "The US taxes income in **layers**. Each layer, or bracket, has its own rate, and only the income *inside* that layer is taxed at that rate. "
             "Moving into a higher bracket never makes your whole income taxed at the higher rate. For 2026, a single filer pays **10%** on taxable income up to **$12,400**, **12%** up to **$50,400**, "
             "and **22%** on the part above that, up to a higher limit."),
        card("A worked example", "Gross pay is **$76,100**. The 2026 single standard deduction is **$16,100**, so taxable income is **$60,000**. "
             "Tax = 10% × 12,400 (**$1,240**) + 12% × 38,000 (**$4,560**) + 22% × 9,600 (**$2,112**) = **$7,912**. "
             "That is about **10.4%** of gross pay. This is your **effective rate**. Your **marginal rate** is 22%, the rate on your next dollar."),
        card("Why you should care", "Your marginal rate decides how much a deduction saves or how much a pre-tax contribution helps. "
             "It also decides whether a Roth or traditional account fits better, which we cover in the next lessons."),
    ], [
        num("Using the 2026 single brackets, how much tax is due on the first $12,400 of taxable income at 10%?", 1240, "12,400 × 0.10 = $1,240.", 0, "$"),
        tf("If a raise moves you into a higher bracket, all of your income is taxed at the higher rate.", False,
           "Only the dollars above the bracket's starting point are taxed at the higher rate. A raise never lowers your take-home pay because of brackets."),
        mc("In the example, what is the marginal rate?", ["10%", "22%", "10.4%"], 1, "Taxable income reaches the 22% bracket, so the next dollar is taxed at 22%. The 10.4% is the effective rate."),
    ], [("IRS: 2026 tax inflation adjustments (Rev. Proc. 2025-32)", "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill"),
        ("Tax Foundation: 2026 tax brackets", "https://taxfoundation.org/data/all/federal/2026-tax-brackets/")], ("marginal_rate", "filing_status", "standard_deduction")),

    lesson("deductions_credits", "Deductions versus credits", 4, [
        card("Two different tools", "A **deduction** lowers the income you are taxed on. A **credit** lowers your tax bill directly, dollar for dollar. A **$1,000 credit** saves $1,000. "
             "A **$1,000 deduction** for someone in the 22% bracket saves **$220**."),
        card("Standard or itemized", "Most people take the **standard deduction**, a flat amount. For 2026 it is **$16,100** for single filers, **$32,200** for married couples filing jointly and "
             "**$24,150** for heads of household. You itemize only when your list of deductible costs (mortgage interest, state and local taxes up to a limit, charity) is larger."),
        card("Common credits", "Examples include the **Child Tax Credit**, the **Earned Income Tax Credit** and education credits. Some are **refundable**, meaning you can get money back even if you owe no tax. "
             "Use IRS tools or free help (VITA) to find those that apply to you."),
    ], [
        mc("Which saves more: a $1,000 credit or a $1,000 deduction at the 22% bracket?", ["The credit", "The deduction", "They are equal"], 0, "The credit saves $1,000. The deduction saves $220."),
        num("The 2026 standard deduction for a single filer is how many dollars?", 16100, "It is $16,100 for tax year 2026.", 0, "$"),
        tf("You should itemize whenever you have any deductible expense.", False, "Itemize only if your deductible costs add up to more than the standard deduction."),
    ], [("IRS: 2026 tax inflation adjustments", "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill"),
        ("IRS: Free tax help (VITA)", "https://www.irs.gov/individuals/free-tax-return-preparation-for-qualifying-taxpayers")], ("standard_deduction", "filing_status")),

    lesson("withholding", "Withholding, refunds and your W-4", 4, [
        card("Taxes are paid as you go", "Your employer **withholds** income tax from each paycheck based on your **Form W-4**, then sends it to the IRS. At filing time, your true tax is compared with what was withheld. "
             "More withheld than owed gives a **refund**. Less gives a **bill**."),
        card("A big refund is not a bonus", "A refund is your own money returned after an interest-free loan to the government. Some people like it as forced saving. "
             "If you would rather have the cash each month, you can adjust your W-4. Under-withholding can bring a bill and sometimes a penalty."),
        card("Check your withholding", "Use the IRS **Tax Withholding Estimator** after a raise, a new job, marriage, a new child or a side business. Aim to owe little and get back little."),
    ], [
        mc("What is a tax refund?", ["A reward for good filing", "Money you overpaid during the year, returned to you", "Extra income from the government"], 1, "It is your own over-paid tax."),
        tf("You can change how much is withheld from your pay by updating your W-4.", True, "You give a new Form W-4 to your employer."),
        mc("When is it smart to re-check your withholding?", ["After a raise, new job or life change", "Only at age 65", "Never"], 0, "Life changes alter your tax picture, so check after them."),
    ], [("IRS: Tax Withholding Estimator", "https://www.irs.gov/individuals/tax-withholding-estimator")], ("take_home_pay", "filing_status")),

    lesson("tax_now_later", "Tax now or tax later: pre-tax vs Roth", 5, [
        card("Two ways to be taxed once", "Retirement money gets taxed **either when you put it in or when you take it out**. With **pre-tax (traditional)** accounts, you get a deduction now and pay tax on withdrawals. "
             "With **Roth** accounts, you pay tax now and withdrawals are tax-free if the rules are met."),
        card("The rate comparison", "If you expect a **lower** tax rate in retirement than today, pre-tax usually wins. If you expect a **higher** rate, Roth usually wins. "
             "Example: **$1,000** pre-tax at a 22% rate costs only **$780** of take-home pay, while a Roth costs the full $1,000. If the account later grows to $5,000 and you pay 12% on withdrawal, "
             "the pre-tax account gives you $4,400 after tax, and the Roth gives you $5,000 for a $1,000 cost today."),
        card("Mix both", "Nobody knows future tax laws. Holding both pre-tax and Roth gives you **choices** later. Early in a career, many people lean Roth because their rate is low. "
             "At peak income, many lean pre-tax."),
    ], [
        num("You put $1,000 pre-tax into a 401(k) at a 22% marginal rate. How much less take-home pay is that, in dollars?", 780, "1,000 × (1 − 0.22) = $780.", 0, "$"),
        mc("When does a Roth account usually beat a traditional one?", ["When you expect a higher tax rate later", "When you expect a lower tax rate later", "Never"], 0, "You pay tax now at a lower rate and avoid it later at a higher rate."),
        tf("Having both Roth and pre-tax money gives you flexibility in retirement.", True, "You can choose which account to withdraw from to manage each year's taxes."),
    ], [("IRS: Roth IRAs", "https://www.irs.gov/retirement-plans/roth-iras"), ("Bogleheads wiki: Traditional versus Roth", "https://www.bogleheads.org/wiki/Traditional_versus_Roth")],
        ("roth_traditional", "pre_tax_contribution", "marginal_rate")),

    lesson("investment_taxes", "How investments are taxed", 5, [
        card("Short-term versus long-term", "Selling an investment for a profit creates a **capital gain**. If you held it **one year or less**, the gain is taxed like ordinary income. "
             "If you held it **more than a year**, it is a **long-term gain** with lower rates: **0%, 15% or 20%** depending on income."),
        card("2026 thresholds", "For a single filer in 2026, the long-term rate is **0%** on taxable income up to **$49,450**, **15%** up to **$545,500**, and **20%** above that. "
             "For married couples filing jointly, the 0% limit is **$98,900**. Dividends from qualifying stocks get the same lower rates."),
        card("Smart habits", "Hold investments **more than a year** when you can. Use **retirement accounts**, where growth is not taxed each year. "
             "**Tax-loss harvesting** means selling a loser to offset gains, but the **wash-sale rule** blocks you from buying the same investment within 30 days before or after."),
    ], [
        mc("A stock held 18 months is sold at a gain. How is it taxed?", ["Like ordinary income", "At long-term capital gains rates", "It is not taxed"], 1, "More than a year makes it a long-term gain."),
        tf("In 2026, a single filer with taxable income of $40,000 pays 0% federal tax on long-term gains that fit under $49,450.", True,
           "The 0% rate applies to long-term gains up to the threshold of taxable income, $49,450 for single filers."),
        mc("What does the wash-sale rule prevent?", ["Selling at a loss and quickly buying the same investment to claim the loss", "Holding stocks for over a year", "Buying index funds"], 0,
           "You cannot claim the loss if you buy a substantially identical investment within 30 days before or after the sale."),
    ], [("IRS: Topic 409, capital gains and losses", "https://www.irs.gov/taxtopics/tc409"), ("IRS: 2026 tax inflation adjustments", "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill")],
        ("taxable_account", "marginal_rate")),

    lesson("filing_basics", "Filing your return without fear", 4, [
        card("What you need", "Gather your **W-2** (wages), **1099s** (interest, dividends, side income, sales), and records of deductions. Most people file by mid-April for the prior year. "
             "Your filing status (single, married filing jointly, head of household) changes your brackets and standard deduction."),
        card("Free and low-cost help", "The IRS **Free File** program offers free software to people under an income limit, and **VITA** gives free in-person help to people with modest incomes. "
             "If you have a business, rental income or complex investments, a **CPA or enrolled agent** is often worth the fee."),
        card("Keep records and file late rarely", "Keep returns and key records for at least **three years**. If you cannot pay, still file on time and set up a payment plan. "
             "The penalty for failing to file is larger than the penalty for failing to pay."),
    ], [
        mc("Which form reports your wages?", ["W-2", "1099-DIV", "Schedule SE"], 0, "A W-2 reports wages from an employer."),
        tf("If you cannot pay your tax bill, it is best to simply not file.", False, "File on time anyway. The failure-to-file penalty is bigger, and payment plans exist."),
        mc("About how long should you keep your tax records?", ["Three years or more", "One month", "Until you file"], 0, "The IRS generally has three years to audit, and longer in some cases."),
    ], [("IRS: Filing", "https://www.irs.gov/filing"), ("IRS: Free tax help (VITA)", "https://www.irs.gov/individuals/free-tax-return-preparation-for-qualifying-taxpayers")],
        ("filing_status", "standard_deduction")),
], checked="December 2026")
