"""
Verified scoring methods (Step 9). Pure Python: no database, no Streamlit.

Two published methods that sit next to the SalaryStrat score:

1. CFPB FINANCIAL WELL-BEING SCALE (10-item standard version, self-administered).
   Published by the US Consumer Financial Protection Bureau. Ten statements are answered on a 5-point scale,
   each answer is worth 0-4 points (some statements are reverse-scored), the 0-40 total is converted to a 0-100
   score with the CFPB's published lookup table for people aged 18-61 or 62+.
   PUBLISHED: the items, the answer values and the conversion table (copied from the CFPB scoring worksheet).
   NOT PUBLISHED: any "good/bad" cut-offs, and the scale measures how a person FEELS, not their numbers.
   Source: https://www.consumerfinance.gov/data-research/research-reports/financial-well-being-scale/

2. BENCHMARK SCORECARD: five widely quoted ratios, each compared with a published target.
   PUBLISHED: the targets and who publishes them (see BENCHMARKS).
   OUR INTERPRETATION (said in the app): how far from a target counts as what score, equal weights, and
   the straight-line fill-in between Fidelity's age milestones. A missing input means "unscored", never zero.
"""
from dataclasses import dataclass, field

# ----------------------------------------------------------------------------------- CFPB scale
CFPB_SOURCE = "https://www.consumerfinance.gov/data-research/research-reports/financial-well-being-scale/"
PART1 = ["Completely", "Very well", "Somewhat", "Very little", "Not at all"]
PART2 = ["Always", "Often", "Sometimes", "Rarely", "Never"]

# (statement, answer labels, True if the first label scores 4 and the last 0; False for reverse-scored items)
CFPB_ITEMS = [
    ("I could handle a major unexpected expense", PART1, True),
    ("I am securing my financial future", PART1, True),
    ("Because of my money situation, I feel like I will never have the things I want in life", PART1, False),
    ("I can enjoy life because of the way I'm managing my money", PART1, True),
    ("I am just getting by financially", PART1, False),
    ("I am concerned that the money I have or will save won't last", PART1, False),
    ("Giving a gift for a wedding, birthday or other occasion would put a strain on my finances for the month", PART2, False),
    ("I have money left over at the end of the month", PART2, True),
    ("I am behind with my finances", PART2, False),
    ("My finances control my life", PART2, False),
]

# total response value (0-40) -> score, self-administered questionnaire: (ages 18-61, ages 62+)
CFPB_TABLE = {
    0: (14, 14), 1: (19, 20), 2: (22, 24), 3: (25, 26), 4: (27, 29), 5: (29, 31), 6: (31, 33), 7: (32, 35),
    8: (34, 36), 9: (35, 38), 10: (37, 39), 11: (38, 41), 12: (40, 42), 13: (41, 44), 14: (42, 45), 15: (44, 46),
    16: (45, 48), 17: (46, 49), 18: (47, 50), 19: (49, 52), 20: (50, 53), 21: (51, 54), 22: (52, 56), 23: (54, 57),
    24: (55, 58), 25: (56, 60), 26: (58, 61), 27: (59, 63), 28: (60, 64), 29: (62, 66), 30: (63, 67), 31: (65, 69),
    32: (66, 71), 33: (68, 73), 34: (69, 75), 35: (71, 77), 36: (73, 79), 37: (75, 82), 38: (78, 84), 39: (81, 88),
    40: (86, 95),
}
OLDER_AGE = 62


class ScoreError(ValueError):
    """Bad input. The message is safe to show to the user."""


def cfpb_item_value(item_index: int, choice: int) -> int:
    """Points (0-4) for answer `choice` (0 = first label shown, 4 = last) on item `item_index` (0-9)."""
    _, labels, forward = CFPB_ITEMS[item_index]
    if isinstance(choice, bool) or not isinstance(choice, int) or not 0 <= choice < len(labels):
        raise ScoreError("Answer every question.")
    return 4 - choice if forward else choice


@dataclass(frozen=True)
class CfpbResult:
    total: int                 # 0-40
    score: int                 # 0-100 (the table's output; observed range 14-95)
    age_group: str             # "18-61" or "62+"
    values: list[int]          # points per item


def score_cfpb(choices: list[int], age: int | None) -> CfpbResult:
    """`choices`: one answer index (0-4, first label to last label as shown) for each of the 10 statements."""
    if not isinstance(choices, (list, tuple)) or len(choices) != len(CFPB_ITEMS):
        raise ScoreError("Answer all 10 questions to get a score.")
    if age is None or isinstance(age, bool) or not isinstance(age, int) or not 18 <= age <= 120:
        raise ScoreError("This scale is for adults: set your age (18 or older) on your account first.")
    values = [cfpb_item_value(i, c) for i, c in enumerate(choices)]
    total = sum(values)
    older = age >= OLDER_AGE
    return CfpbResult(total, CFPB_TABLE[total][1 if older else 0], "62+" if older else "18-61", values)


# ------------------------------------------------------------------------------ benchmark scorecard
@dataclass(frozen=True)
class Benchmark:
    key: str
    label: str
    target: str                # shown to the person
    published: str             # what the source actually publishes
    interpretation: str        # what we added
    source: str
    url: str


BENCHMARKS = {
    "emergency": Benchmark(
        "emergency", "Emergency savings", "3 to 6 months of essential expenses",
        "Saving three to six months of expenses is the standard guidance (St. Louis Fed, Fidelity).",
        "Full marks at 3 months; below that the score rises in a straight line from 0.",
        "St. Louis Fed, Page One Economics (Sep 2025)",
        "https://www.stlouisfed.org/publications/page-one-economics/2025/sep/when-unexpected-happens-be-ready-with-emergency-fund"),
    "housing": Benchmark(
        "housing", "Housing cost", "28% or less of gross income",
        "The 28/36 rule: housing no more than 28% of gross monthly income.",
        "Full marks at or under 28%; the score falls in a straight line to 0 at twice the target.",
        "Chase, the 28/36 rule", "https://chase.com/personal/mortgage/education/buying-a-home/28-36-rule"),
    "debt": Benchmark(
        "debt", "Total debt payments", "36% or less of gross income",
        "The 28/36 rule: housing plus all other debt payments no more than 36% of gross monthly income.",
        "Full marks at or under 36%; the score falls in a straight line to 0 at twice the target.",
        "Chase, the 28/36 rule", "https://chase.com/personal/mortgage/education/buying-a-home/28-36-rule"),
    "retire_rate": Benchmark(
        "retire_rate", "Retirement saving rate", "15% of pre-tax income, including employer match",
        "Aim to save at least 15% of pre-tax income each year, including any employer match.",
        "Full marks at 15%; below that the score rises in a straight line from 0.",
        "Fidelity, how much should I save for retirement?", "https://fidelity.com/viewpoints/retirement/how-much-money-should-I-save"),
    "retire_multiple": Benchmark(
        "retire_multiple", "Retirement savings vs. salary", "1x salary by 30, 3x by 40, 6x by 50, 8x by 60, 10x by 67",
        "Fidelity's milestones: 1x by 30, 3x by 40, 6x by 50, 8x by 60, 10x by 67 (it also lists 4x at 45 and 7x at 55).",
        "Between milestones we draw a straight line; from 25 to 30 we scale up from 0 to 1x; under 25 it is not scored. "
        "Full marks at or above the milestone.",
        "Fidelity, retirement guidelines", "https://fidelity.com/viewpoints/retirement/retirement-guidelines"),
}
HOUSING_TARGET, DEBT_TARGET, RATE_TARGET, EMERGENCY_TARGET = 0.28, 0.36, 0.15, 3.0
MILESTONES = [(25, 0.0), (30, 1.0), (40, 3.0), (45, 4.0), (50, 6.0), (55, 7.0), (60, 8.0), (67, 10.0)]
BAND_STRONG, BAND_OK = 75.0, 50.0


def milestone_multiple(age: int) -> float | None:
    """Recommended savings as a multiple of salary at `age`, straight lines between published milestones."""
    if age < MILESTONES[0][0]:
        return None
    if age >= MILESTONES[-1][0]:
        return MILESTONES[-1][1]
    for (a0, m0), (a1, m1) in zip(MILESTONES, MILESTONES[1:]):
        if a0 <= age <= a1:
            return m0 + (m1 - m0) * (age - a0) / (a1 - a0)
    return None


def _up_to_target(value: float, target: float) -> float:
    return max(0.0, min(1.0, value / target)) * 100


def _down_from_target(value: float, target: float) -> float:
    return 100.0 if value <= target else max(0.0, 100.0 * (2 * target - value) / target)


def band(score: float | None) -> str:
    return "unscored" if score is None else "strong" if score >= BAND_STRONG else "ok" if score >= BAND_OK else "weak"


@dataclass
class RatioResult:
    key: str
    label: str
    value: float | None
    value_text: str
    target: str
    score: float | None
    status: str                 # strong | ok | weak | unscored
    reason: str                 # why it is unscored, else ""
    source: str
    url: str
    published: str
    interpretation: str


@dataclass
class BenchmarkResult:
    score: float | None
    grade: str | None
    ratios: list[RatioResult]
    unscored: dict = field(default_factory=dict)

    def ratio(self, key: str) -> RatioResult:
        return next(r for r in self.ratios if r.key == key)


def _grade(score: float) -> str:
    return "Excellent" if score >= 90 else "Good" if score >= 75 else "Fair" if score >= 60 else "Needs work" if score >= 40 else "At risk"


def _num(inputs: dict, key: str) -> float | None:
    v = inputs.get(key)
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")) or v < 0:
        raise ScoreError(f"{key} must be a number of zero or more.")
    return float(v)


def score_benchmark(inputs: dict) -> BenchmarkResult:
    """inputs (all monthly unless noted; None or missing = unknown):
       annual_gross, age, essential_monthly, liquid_savings, housing_monthly, other_debt_payments_monthly,
       retirement_contrib_monthly (your deposits + employer match), retirement_balance."""
    gross = _num(inputs, "annual_gross")
    age = inputs.get("age")
    if age is not None and (isinstance(age, bool) or not isinstance(age, int) or not 0 < age < 130):
        raise ScoreError("age must be a whole number.")
    monthly_gross = gross / 12 if gross else None
    essential, liquid = _num(inputs, "essential_monthly"), _num(inputs, "liquid_savings")
    housing, other_debt = _num(inputs, "housing_monthly"), _num(inputs, "other_debt_payments_monthly")
    contrib, balance = _num(inputs, "retirement_contrib_monthly"), _num(inputs, "retirement_balance")

    def make(key, value, value_text, score, reason=""):
        b = BENCHMARKS[key]
        return RatioResult(key, b.label, value, value_text, b.target, None if score is None else round(score, 1),
                           band(score), reason, b.source, b.url, b.published, b.interpretation)

    out = []
    if essential and liquid is not None:
        m = liquid / essential
        out.append(make("emergency", m, f"{m:.1f} months", _up_to_target(m, EMERGENCY_TARGET)))
    else:
        out.append(make("emergency", None, "-", None, "needs essential expenses and savings"))
    if monthly_gross and housing is not None:
        r = housing / monthly_gross
        out.append(make("housing", r, f"{r * 100:.0f}% of gross", _down_from_target(r, HOUSING_TARGET)))
    else:
        out.append(make("housing", None, "-", None, "needs gross income and housing costs"))
    if monthly_gross and housing is not None and other_debt is not None:
        r = (housing + other_debt) / monthly_gross
        out.append(make("debt", r, f"{r * 100:.0f}% of gross", _down_from_target(r, DEBT_TARGET)))
    else:
        out.append(make("debt", None, "-", None, "needs gross income, housing costs and debt payments"))
    if gross and contrib is not None:
        r = contrib * 12 / gross
        out.append(make("retire_rate", r, f"{r * 100:.0f}% of gross", _up_to_target(r, RATE_TARGET)))
    else:
        out.append(make("retire_rate", None, "-", None, "needs gross income and retirement contributions"))
    if gross and balance is not None and age is not None:
        goal = milestone_multiple(age)
        if goal is None:
            out.append(make("retire_multiple", balance / gross, f"{balance / gross:.1f}x salary", None,
                            "the milestones start at age 25"))
        else:
            mult = balance / gross
            score = 100.0 if goal <= 0 else _up_to_target(mult, goal)
            out.append(make("retire_multiple", mult, f"{mult:.1f}x salary (goal {goal:.1f}x at {age})", score))
    else:
        out.append(make("retire_multiple", None, "-", None, "needs gross income, age and retirement balances"))

    scored = [r.score for r in out if r.score is not None]
    score = round(sum(scored) / len(scored), 1) if scored else None
    return BenchmarkResult(score, None if score is None else _grade(score), out,
                           {r.key: r.reason for r in out if r.score is None})
