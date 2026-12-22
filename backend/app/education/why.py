"""
"Why am I seeing this?" for the Financial Health Score and each of its six parts (Step 13).

Three short answers per part: what it measures, how the number is worked out, and what would raise it. The numbers
(weights, thresholds) are read from the financial engine, so these texts cannot drift away from what is calculated.
`glossary` lists the glossary keys a reader may want next.
"""
from dataclasses import dataclass

from backend.app.financial_engine import emergency_fund as ef
from backend.app.financial_engine import financial_health as fh
from backend.app.financial_engine import investment_analysis as ia
from backend.app.financial_engine import retirement_analysis as ra
from backend.app.financial_engine import savings_analysis as sa


@dataclass(frozen=True)
class Why:
    key: str
    title: str
    measures: str
    how: str
    improve: str
    glossary: tuple = ()


def _w(key: str) -> str:
    return f"{fh.DEFAULT_CATEGORY_WEIGHTS[key]:.0%}"


def _months() -> str:
    values = sorted(set(ef.RECOMMENDED_MONTHS_BY_STABILITY.values()))
    return ", ".join(f"{v:g}" for v in values[:-1]) + f" or {values[-1]:g}"


WHY = {
    "composite": Why(
        "composite", "Financial Health Score",
        "How well your money is set up overall, in six parts: emergency savings, debt, saving, retirement, insurance and investing.",
        f"Each part is scored 0 to 100. The score is a weighted average: emergency savings {_w('emergency')}, debt {_w('debt')}, saving "
        f"{_w('savings')}, retirement {_w('retirement')}, insurance {_w('insurance')} and investing {_w('investment')}. A part with "
        "no data is left out and the others are re-weighted. It is never counted as zero.",
        "Work on the part that costs you the most points, shown as Biggest Risk. Raising a heavy part moves the total the most.",
        ("financial_health_score", "points_lost")),
    "emergency": Why(
        "emergency", "Emergency savings",
        "How many months of essential spending your cash could cover if your income stopped.",
        f"Your cash savings divided by your monthly essential spending gives the months covered. That is divided by your target and "
        f"shown as a percent, up to 100. Your target is {_months()} months, depending on how stable your income is.",
        "Build up savings in an account you can reach quickly, or lower essential costs. A steadier income also lowers the target.",
        ("emergency_fund", "months_covered")),
    "debt": Why(
        "debt", "Debt load",
        "How heavy your debt payments are compared with your income, and whether any of the debt is very expensive.",
        f"The score is 100 while debt payments are at most {fh.DTI_FULL_SCORE_CEILING:.0%} of your gross income. It falls in a straight line "
        f"to 0 at {fh.DTI_ZERO_SCORE_FLOOR:.0%}. Then up to {fh.TOXIC_PENALTY_MAX:g} points come off if you hold high-interest debt, "
        "more for larger balances.",
        "Pay down the highest-rate debt first. Lower payments by refinancing or paying off a loan completely also help. Raising income lowers the ratio.",
        ("dti", "high_interest_debt", "apr")),
    "savings": Why(
        "savings", "Savings rate",
        "How much of your income you keep each month instead of spending.",
        f"Your savings rate divided by the target of {sa.DEFAULT_TARGET_SAVINGS_RATE:.0%}, shown as a percent up to 100. "
        "Spending more than you earn scores 0.",
        "Cut a flexible cost, earn more, or automate a transfer to savings on payday. Even a small rise moves the score.",
        ("savings_rate", "monthly_surplus")),
    "retirement": Why(
        "retirement", "Retirement progress",
        "Whether your current retirement savings and contributions are on track to reach your retirement target.",
        f"Your projected savings at retirement (in today's dollars, including any employer match) are divided by your target. "
        f"The target is your wanted yearly spending divided by {ra.DEFAULT_SAFE_WITHDRAWAL_RATE:.0%}. The result is shown as a percent up to 100.",
        "Contribute at least enough to get the full employer match, then raise your contribution over time. Retiring later also helps.",
        ("nest_egg", "safe_withdrawal_rate", "employer_match")),
    "insurance": Why(
        "insurance", "Insurance protection",
        "Whether your life, disability and health insurance cover the gaps your situation could create.",
        "The app estimates the cover you need and compares it with what you entered. The score is the share of that need you have covered.",
        "Close the biggest gap first: for example, add disability cover through work, or life cover if someone depends on your income.",
        ("insurance_coverage", "life_insurance", "disability_insurance", "health_insurance")),
    "investment": Why(
        "investment", "Investment mix",
        "Whether your investments are spread sensibly between stocks, bonds and cash for your age and risk tolerance, and not stuck in one company.",
        f"We compare your mix with a target of {ia.DEFAULT_EQUITY_BASE_AGE} minus your age in stocks, moved up or down for your risk "
        f"tolerance. The score is how close you are, minus up to {ia.MAX_CONCENTRATION_PENALTY:g} points if more than "
        f"{ia.DEFAULT_SINGLE_STOCK_THRESHOLD:.0%} of your money is in one stock.",
        "Direct new contributions to the part that is under target, rebalance, and use broad funds instead of single stocks.",
        ("asset_allocation", "rebalancing", "concentration", "diversification")),
}
