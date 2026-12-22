"""Small display helpers shared by every page."""


def money(value, cents: bool = False) -> str:
    if value is None:
        return "—"
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}" if cents else f"{sign}${abs(value):,.0f}"


def compact_money(value) -> str:
    """$1.51M, $842K, $950: for places too narrow for every digit."""
    if value is None:
        return "—"
    sign, v = ("-" if value < 0 else ""), abs(float(value))
    if v >= 1_000_000_000:
        return f"{sign}${v / 1e9:.2f}B"
    if v >= 1_000_000:
        return f"{sign}${v / 1e6:.2f}M"
    if v >= 1_000:
        return f"{sign}${v / 1e3:.0f}K"
    return f"{sign}${v:,.0f}"


def pct(value, digits: int = 1) -> str:
    return "—" if value is None else f"{value * 100:.{digits}f}%"


def months(value) -> str:
    return "never at this rate" if value is None else f"{value:g} months"


PRIORITY_LABELS = {1: "Critical", 2: "High", 3: "Medium", 4: "Low"}
CATEGORY_LABELS = {
    "emergency": "Emergency Reserve", "debt": "Debt Service & Leverage", "savings": "Savings Rate",
    "retirement": "Retirement Progress", "insurance": "Insurance Protection", "investment": "Investment Allocation",
}


def score_badge(score: float) -> str:
    return "🟢" if score >= 75 else "🟡" if score >= 60 else "🔴"