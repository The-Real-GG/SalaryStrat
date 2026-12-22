"""Unit 9: speculation: day trading, options, crypto and leverage. Honest about the odds."""
from backend.app.education.lessons import card, lesson, mc, num, order, tf, unit

UNIT = unit("speculation", "Day Trading, Options & Crypto", "What the evidence says about trading, and how to size a 'play money' bucket.", "🎲", "coral", [
    lesson("invest_vs_speculate", "Investing versus speculating", 4, [
        card("Two different things", "**Investing** means owning assets that produce earnings, interest or rent over time, and holding them for years. **Speculating** means betting that a price will move, "
             "often over days or weeks, where one side's gain is often the other's loss, after costs. Both are legal. They carry very different odds."),
        card("Why it feels easy", "Apps with confetti, instant fills and social media wins make trading feel like a game. A few big winners are visible. The many losers are quiet. "
             "This is called **survivorship bias**, and it makes the odds look better than they are."),
        card("A healthy rule", "If you want to speculate, use a **separate, small 'play money' account**, funded only after your emergency fund, match and retirement savings are on track. "
             "Many planners use a limit of **5% of investable money or less**, and treat it as already spent."),
    ], [
        mc("Which is closest to investing?", ["Buying a broad fund and holding it for decades", "Buying options that expire Friday", "Trading a meme stock for a quick jump"], 0, "Investing means owning productive assets for the long run."),
        tf("Seeing a lot of trading winners on social media shows that most traders win.", False, "You mostly see the winners. Survivorship bias hides the losers."),
        mc("Where should 'play money' come from?", ["Your emergency fund", "What remains after your core goals are funded", "Borrowing on a card"], 1, "Speculate only with money you can afford to lose."),
    ], [("Investor.gov: Introduction to investing", "https://www.investor.gov/introduction-investing"), ("Barber & Odean (2000): Trading is hazardous to your wealth, Journal of Finance", "https://doi.org/10.1111/0022-1082.00226")],
        ("kelly",)),

    lesson("day_trading", "Day trading: what the research found", 5, [
        card("Heavy trading costs money", "Researchers Brad Barber and Terrance Odean studied **66,465 households** from 1991 to 1996. The households that **traded the most** earned **11.4%** a year while the market returned "
             "**17.9%**. Their conclusion: trading is hazardous to your wealth. Overconfidence leads people to trade too much."),
        card("Trying to do it for a living", "A study of the Brazilian futures market followed every person who started day trading between 2013 and 2015. Of those who kept going for **more than 300 days**, "
             "**97% lost money**. Only **1.1%** earned more than the Brazilian minimum wage, and the authors found no evidence of learning by doing."),
        card("The rules changed, the odds did not", "In 2026, FINRA replaced its old **pattern day trader** rule, which had required $25,000 in a margin account to day trade often, with new intraday margin standards that took effect in June. "
             "That makes it easier to trade often. It does not make it more likely that you will win."),
    ], [
        num("In the Barber and Odean study, the most active traders earned 11.4% a year while the market earned 17.9%. How many percentage points did they trail by?", 6.5, "17.9 − 11.4 = 6.5 percentage points a year.", 0.05, "points"),
        tf("In the Brazilian study, most people who kept day trading for over 300 days made money.", False, "97% of them lost money."),
        mc("What did the 2026 FINRA change do?", ["Guaranteed profits for small traders", "Replaced the $25,000 pattern day trader rule with new margin standards", "Banned day trading"], 1,
           "It removed the day-trade count and $25,000 minimum, which lowers barriers but not the risk."),
    ], [("Barber & Odean (2000): Trading is hazardous to your wealth", "https://doi.org/10.1111/0022-1082.00226"),
        ("Chague, De-Losso & Giovannetti (2020): Day trading for a living?", "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3423101"),
        ("FINRA Regulatory Notice 26-10: new intraday margin standards", "https://www.finra.org/rules-guidance/notices/26-10")],
        ("kelly", "leverage")),

    lesson("options", "Options: rights that can expire worthless", 5, [
        card("What an option is", "An **option** is a contract giving you the right, but not the duty, to buy (a **call**) or sell (a **put**) a stock at a set price before a set date. "
             "One contract usually covers **100 shares**. The price you pay for it is the **premium**."),
        card("Why they are risky", "Options **expire**. If you buy a call and the stock does not rise above your price in time, the option can expire worthless and you lose the **whole premium**. "
             "Buying options has limited loss but a high chance of losing all of it. **Selling** options can expose you to losses far larger than what you were paid."),
        card("When they have a role", "Professionals use options to **hedge** other holdings. For a beginner, options are speculation with a clock. "
             "If you try them, learn from the **Options Clearing Corporation's** free education and start with money you can lose entirely."),
    ], [
        mc("A call option you bought expires with the stock below your strike price. What is the result?", ["You keep the premium", "The option expires worthless and you lose the premium", "You owe the difference"], 1,
           "When you buy an option, the most you can lose is the premium, and that is exactly what you lose."),
        num("One standard options contract usually covers how many shares?", 100, "Standard US stock options cover 100 shares per contract.", 0, "shares"),
        tf("Selling an option can lead to losses much bigger than the money you collected.", True, "Some short option positions have very large, sometimes unlimited, risk."),
    ], [("Options Clearing Corporation: Characteristics and risks of standardized options", "https://www.theocc.com/"),
        ("Investor.gov: Options", "https://www.investor.gov/introduction-investing")], ("leverage", "volatility")),

    lesson("crypto", "Crypto: what it is and what it isn't", 5, [
        card("What it is", "**Cryptocurrencies** such as Bitcoin are digital assets recorded on a shared ledger. Their prices swing sharply, often more than stocks. "
             "They do not pay dividends or interest by themselves, so returns depend on someone else paying more later."),
        card("What protection you don't have", "Crypto held on an exchange is **not FDIC insured**, and **SIPC** does not cover crypto losses from price drops or from many exchange failures. "
             "Lost passwords or keys can mean lost money. Crypto is a favorite tool of scammers, because transfers cannot be reversed."),
        card("Taxes", "The IRS treats digital assets as **property**. Selling, swapping one coin for another, or spending crypto can create taxable gains or losses. "
             "Keep records of what you paid and when."),
    ], [
        tf("Crypto held at an exchange is insured by the FDIC.", False, "FDIC insurance covers bank deposits, not crypto."),
        mc("How does the IRS treat cryptocurrency?", ["As property", "As cash", "As tax-free"], 0, "Digital assets are treated as property, so sales and swaps can create gains or losses."),
        mc("Which is a red flag for a scam?", ["Guaranteed high returns and pressure to act now", "A written fee schedule", "A regulated firm"], 0, "Guarantees and urgency are classic fraud signals."),
    ], [("IRS: Digital assets", "https://www.irs.gov/filing/digital-assets"), ("Investor.gov: Crypto assets", "https://www.investor.gov/introduction-investing"),
        ("FTC: Cryptocurrency scams", "https://consumer.ftc.gov/articles/what-know-about-cryptocurrency-and-scams")], ("volatility",)),

    lesson("leverage_sizing", "Leverage, margin and sizing a bet", 5, [
        card("Borrowing to invest", "**Leverage** means using borrowed money to make a bigger bet. A **margin loan** lets you borrow from your broker against your holdings. "
             "It magnifies gains **and losses**. With 2× leverage, a **30%** drop in the investment is a **60%** loss of your money, and the broker can force a sale if your account falls too low (a **margin call**)."),
        card("How much to bet", "The **Kelly criterion** is a formula for how much to put at risk when you have a real edge. It has an uncomfortable lesson: if you have **no edge**, the right bet is **zero**. "
             "Even with a real edge, full Kelly swings wildly, so many people use a half or quarter of it. SalaryStrat's Dashboard uses Kelly for your stock share."),
        card("Spot the sales pitch", "Be careful with 'finfluencers', paid courses, signals services and promises of income. Check any adviser at **Investor.gov/CRS** and any broker at **FINRA BrokerCheck**. "
             "If it sounds guaranteed, it is not."),
    ], [
        num("You use 2x leverage and your investment falls 30%. Your money falls by what percent?", 60, "2 × 30% = 60%.", 0, "%"),
        mc("According to the Kelly criterion, what is the right bet when you have no edge?", ["Zero", "Half your money", "All of it"], 0, "With no edge, betting only loses money to costs."),
        mc("Where can you check whether a broker is registered?", ["FINRA BrokerCheck", "A social media bio", "The broker's own ads"], 0, "BrokerCheck is the official lookup."),
    ], [("Investor.gov: Margin", "https://www.investor.gov/introduction-investing/investing-basics/glossary/margin"), ("FINRA BrokerCheck", "https://brokercheck.finra.org/"),
        ("Kelly (1956): A new interpretation of information rate, Bell System Technical Journal", "")], ("kelly", "leverage", "expected_return")),
], checked="December 2026")
