"""Unit 10: insurance and estate planning."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("protection", "Insurance & Estate Planning", "Protect what you have built, and make sure it goes where you want.", "🛡️", "teal", [
    lesson("health_insurance", "Health insurance, decoded", 5, [
        card("The four words", "**Premium** is what you pay each month to have coverage. **Deductible** is what you pay yourself each year before the plan starts sharing costs. **Copay** is a fixed fee for a visit. "
             "**Coinsurance** is the share you pay after the deductible, such as 20%."),
        card("Your safety cap", "The **out-of-pocket maximum** is the most you pay in a year for covered, in-network care. After that, the plan pays 100%. Choose a plan by adding the **premiums plus the most you might pay**, "
             "not by the premium alone. Always check that your doctors are **in-network**."),
        card("An example", "You have a **$1,500** deductible and **20%** coinsurance. A $5,000 procedure costs you $1,500, plus 20% of the remaining $3,500, which is $700. Your total is **$2,200**, "
             "assuming that is under your out-of-pocket maximum."),
    ], [
        num("Deductible $1,500, coinsurance 20%. A $5,000 covered bill costs you how many dollars in total?", 2200, "1,500 + 20% × (5,000 − 1,500) = 1,500 + 700 = $2,200.", 0, "$"),
        mc("What is an out-of-pocket maximum?", ["The most you pay for covered in-network care in a year", "Your monthly premium", "The cost of one visit"], 0, "After you reach it, the plan covers 100% of covered care."),
        tf("The cheapest premium always gives the lowest total cost.", False, "A low premium often comes with a high deductible. Compare the total of premiums and likely costs."),
    ], [("HealthCare.gov: Health insurance glossary", "https://www.healthcare.gov/glossary/"), ("CFPB: Health costs and insurance", "https://www.consumerfinance.gov/consumer-tools/")],
        ("health_insurance", "hsa", "insurance_coverage")),

    lesson("life_disability", "Life and disability insurance", 5, [
        card("Life insurance", "Life insurance pays your family if you die. It matters most when people rely on your income: a partner, children or a co-signed loan. **Term** insurance covers a set period, such as 20 years, "
             "and costs much less than **whole life**. For most families with dependents, term is the simple choice. A common starting guess is **10 to 12 times your income**."),
        card("Disability insurance", "Your ability to earn is your biggest asset, and an illness or injury is more likely than death during your working years. **Long-term disability** insurance replaces part of your income, "
             "typically **60% to 70%**. Check whether your employer offers it, and whether benefits would be taxed."),
        card("Gaps to watch", "Employer life insurance often stops when you leave. Group disability may be small. A stay-at-home parent has economic value too. Use your Dashboard's insurance score as a prompt to check."),
    ], [
        mc("Which life insurance is usually the better fit for a young family on a budget?", ["Term", "Whole life", "None, because it is too expensive"], 0, "Term costs less for the same coverage and covers the years of greatest need."),
        num("Your income is $70,000. At 10 times income, how much life coverage is that, in dollars?", 700000, "70,000 × 10 = $700,000.", 0, "$"),
        tf("Disability insurance typically replaces your full pay.", False, "Most plans replace about 60% to 70% of income."),
    ], [("NAIC: Consumer insurance guides", "https://content.naic.org/consumer"), ("Social Security Administration: Disability benefits", "https://www.ssa.gov/disability")],
        ("life_insurance", "disability_insurance", "insurance_coverage")),

    lesson("property_liability", "Home, auto, renters and umbrella", 4, [
        card("Cover the big losses", "Insurance is for losses you could not pay out of pocket. **Auto** insurance is required nearly everywhere. **Homeowners** or **renters** insurance covers belongings, "
             "damage and liability. Renters insurance is cheap and often forgotten. Ask about **flood** and **earthquake**, which standard policies exclude."),
        card("Pick deductibles on purpose", "A higher **deductible** lowers the premium. Choose the amount you could pay from savings without strain. Review coverage each year and compare quotes every few years."),
        card("Umbrella liability", "An **umbrella policy** adds liability coverage on top of home and auto, often **$1 million** for a few hundred dollars a year. It matters most when you have assets or income someone could target in a lawsuit."),
    ], [
        mc("Which loss is usually NOT covered by a standard homeowners policy?", ["Fire", "Flood", "Theft"], 1, "Flood needs a separate policy."),
        tf("A higher deductible usually lowers your premium.", True, "You take more of the first loss yourself, so the insurer charges less."),
        mc("What does an umbrella policy add?", ["Extra liability coverage", "Free repairs", "Lower taxes"], 0, "It increases the liability limits of your home and auto coverage."),
    ], [("NAIC: Consumer insurance guides", "https://content.naic.org/consumer"), ("FEMA: National Flood Insurance Program", "https://www.floodsmart.gov/")], ("insurance_coverage",)),

    lesson("wills_beneficiaries", "Wills, beneficiaries and powers of attorney", 5, [
        card("Four core documents", "A **will** says who gets your assets and who cares for children. A **durable power of attorney** names someone to handle money if you cannot. "
             "A **healthcare directive** (and proxy) states your medical wishes. A **beneficiary designation** names who receives specific accounts such as a 401(k), IRA or life insurance."),
        card("Beneficiaries beat wills", "Retirement accounts and life insurance go to the **named beneficiary**, no matter what your will says. Check them after **marriage, divorce, births and deaths**, "
             "and name backups. An out-of-date form can send money to an ex."),
        card("Do you need a trust?", "A **trust** can avoid probate and control how money is used, and it is useful for larger estates, children with needs or privacy. "
             "Many people with modest estates do well with a will and good beneficiary forms. In 2026 the federal estate tax applies only above **$15 million** per person. Some states tax smaller estates."),
    ], [
        mc("Your will says your sister inherits your IRA, but the IRA lists your ex as beneficiary. Who gets it?", ["Your sister", "Your ex", "It is split"], 1, "The beneficiary designation controls, not the will."),
        tf("In 2026 the federal estate tax applies to estates below $5 million.", False, "The 2026 federal exemption is $15 million per person."),
        mc("Which document lets someone pay your bills if you are incapacitated?", ["Durable power of attorney", "Beneficiary form", "A budget"], 0, "A durable power of attorney names an agent to act for you."),
    ], [("IRS: Estate tax", "https://www.irs.gov/businesses/small-businesses-self-employed/estate-tax")],
        ("net_worth",)),

    lesson("protect_plan", "Your protection checklist", 3, [
        card("Work from the biggest risks", "Rank by how bad the loss would be and how likely it is: **health**, **income** (disability and life), **liability**, then **property**. Cover the first items before the small ones."),
        card("Annual checkup", "Once a year, review four things: your insurance coverage and deductibles, your beneficiaries, the size of your emergency fund, and your core documents. Put it on the calendar next to your tax prep, so it actually happens."),
        card("Use the app", "The Dashboard's **Insurance Protection** score compares your coverage with common targets. Add your policies under **My Portfolio**, and the score and recommendations will use them."),
    ], [
        order("Rank these risks from the biggest financial blow to the smallest, in a typical case.",
              ["A serious illness without health coverage", "Losing your income to disability", "A lawsuit with no liability coverage", "A cracked phone screen"],
              "Large, hard-to-repair losses come first. A phone screen is small."),
        tf("A yearly insurance and beneficiary checkup is a good habit.", True, "Life changes, and so do needs and prices."),
        mc("What do you add under My Portfolio to improve the Insurance Protection score?", ["Your policies", "Your favorite stocks", "Your age"], 0, "The score looks at the coverage you record."),
    ], [("NAIC: Consumer insurance guides", "https://content.naic.org/consumer")], ("insurance_coverage", "financial_health_score")),
], checked="December 2026")
