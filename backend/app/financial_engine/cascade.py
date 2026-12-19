"""
The savings cascade (Step 8): "where should my next dollar go?"  Pure Python: no database, no Streamlit.

Given how much a household can save each month, `build_cascade` walks a fixed order of accounts and puts money
in each until it is full, the money runs out, or the person isn't eligible:

  1. Employer match   (per earner: free money, always first)
  2. High-interest debt (APR 8% or more: a guaranteed return bigger than markets promise)
  3. HSA              (only with a high-deductible health plan; the one triple-tax-advantaged account)
  4. IRA              (Roth when income allows; otherwise a "backdoor Roth" note; household limit, per person)
  5. Max out the 401(k)/403(b)/457/TSP (per earner)
  6. Taxable brokerage (everything left)

Simplifications (shown to the person): amounts are contribution dollars, not paycheck dollars; MAGI is
approximated as gross pay minus pre-tax deferrals; the emergency fund is not a step here (the Dashboard checks it);
after-tax / mega-backdoor 401(k) space is mentioned but never allocated because plans differ.
"""
from dataclasses import dataclass, field

from backend.app.financial_engine import tax
from backend.app.financial_engine import tax_data as D

MONTHS = 12


@dataclass(frozen=True)
class EarnerPlan:
    name: str
    annual_gross: float                 # base pay + bonus
    annual_base: float                  # base pay (employer match is a % of this)
    age: int | None = None
    has_workplace_plan: bool = False    # 401(k)/403(b)/457/TSP available
    match_rate: float = 0.0             # 0.5 = employer adds 50 cents per dollar
    match_cap: float = 0.0              # ... on contributions up to this share of pay (0.06 = 6%)
    current_deferral_monthly: float = 0.0


@dataclass(frozen=True)
class DebtLine:
    name: str
    balance: float
    apr: float                          # 0.2399 = 23.99%


@dataclass(frozen=True)
class CascadeInput:
    monthly_to_allocate: float
    earners: list[EarnerPlan]
    filing_status: str = "single"
    tax_year: int = 2026
    state_rate: float = 0.0
    hsa_coverage: str = "none"          # none | self | family
    current_hsa_monthly: float = 0.0
    current_ira_monthly: float = 0.0
    debts: list[DebtLine] = field(default_factory=list)
    other_pretax_annual: float = 0.0    # HSA/other pre-tax payroll items already in place (lower MAGI)


@dataclass
class Step:
    key: str                            # match | debt | hsa | roth_ira | backdoor_roth | k401 | taxable
    title: str
    owner: str                          # earner name or "Household"
    monthly: float                      # recommended for this step
    annual_limit: float | None          # None = no cap
    current_monthly: float              # what the person already does for this account
    tax_saved_annual: float = 0.0       # income tax saved this year (pre-tax accounts only)
    employer_match_annual: float = 0.0  # free money gained
    status: str = "funded"              # funded | partial | skipped | not_eligible
    why: str = ""
    link_category: str = "other"        # which saved links to show beside this step

    @property
    def annual(self) -> float:
        return round(self.monthly * MONTHS, 2)

    @property
    def room_left_annual(self) -> float | None:
        return None if self.annual_limit is None else max(round(self.annual_limit - self.annual, 2), 0.0)

    @property
    def change_monthly(self) -> float:
        return round(self.monthly - self.current_monthly, 2)


@dataclass
class CascadeResult:
    steps: list[Step]
    allocated_monthly: float
    unallocated_monthly: float
    tax_year: int
    marginal_rate: float                # federal marginal rate used for tax-saved figures
    magi_estimate: float
    notes: list[str] = field(default_factory=list)

    @property
    def tax_saved_annual(self) -> float:
        return round(sum(s.tax_saved_annual for s in self.steps), 2)

    @property
    def match_annual(self) -> float:
        return round(sum(s.employer_match_annual for s in self.steps), 2)


def _r(x: float) -> float:
    return round(max(x, 0.0), 2)


def build_cascade(inp: CascadeInput) -> CascadeResult:
    if inp.monthly_to_allocate != inp.monthly_to_allocate or inp.monthly_to_allocate < 0:
        raise tax.TaxError("Monthly savings must be zero or more.")
    status, year = inp.filing_status, inp.tax_year
    n = len(inp.earners)
    if n == 0:
        raise tax.TaxError("Add income first: the cascade needs at least one earner.")
    if n == 2 and status != "married_joint":
        raise tax.TaxError("A two-earner household files jointly in this version.")

    gross = sum(e.annual_gross for e in inp.earners)
    current_deferrals = sum(e.current_deferral_monthly for e in inp.earners) * MONTHS
    magi = max(gross - current_deferrals - inp.other_pretax_annual - inp.current_hsa_monthly * MONTHS, 0.0)
    taxable = max(magi - tax.standard_deduction(year, status), 0.0)
    mrate = tax.marginal_rate(taxable, year, status)
    saved_rate = mrate + inp.state_rate

    left = float(inp.monthly_to_allocate)
    steps: list[Step] = []
    notes: list[str] = []

    def put(want_monthly: float) -> float:
        nonlocal left
        got = _r(min(want_monthly, left))
        left = _r(left - got)
        return got

    def status_for(got: float, want: float) -> str:
        return "skipped" if got <= 0 else ("funded" if got >= want - 0.005 else "partial")

    # 1 ── employer match
    k401_used: dict[str, float] = {}
    for e in inp.earners:
        if not e.has_workplace_plan:
            continue
        cap_monthly = tax.k401_limit(year, e.age) / MONTHS
        if e.match_rate > 0 and e.match_cap > 0:
            want = min(e.match_cap * e.annual_base / MONTHS, cap_monthly)
            got = put(want)
            k401_used[e.name] = got
            free = got * MONTHS * e.match_rate
            steps.append(Step("match", "Get your full employer match", e.name, got, None, e.current_deferral_monthly,
                              tax_saved_annual=round(got * MONTHS * saved_rate, 2), employer_match_annual=round(free, 2),
                              status=status_for(got, want), link_category="retirement",
                              why=(f"Your employer adds {e.match_rate * 100:.0f} cents per dollar up to {e.match_cap * 100:.0f}% of pay. "
                                   "That is an instant return no investment reliably beats.")))
        else:
            k401_used[e.name] = 0.0
            steps.append(Step("match", "Employer match", e.name, 0.0, None, e.current_deferral_monthly, status="not_eligible",
                              link_category="retirement",
                              why="No employer match entered. If your employer matches, add the match on the Investments tab or in your tax profile."))

    # 2 ── high-interest debt
    toxic = [d for d in inp.debts if d.apr >= D.HIGH_INTEREST_APR and d.balance > 0]
    if toxic:
        bal = sum(d.balance for d in toxic)
        worst = max(toxic, key=lambda d: d.apr)
        want = bal / MONTHS
        got = put(want)
        steps.append(Step("debt", "Pay down high-interest debt", "Household", got, bal, 0.0, status=status_for(got, want),
                          link_category="debt",
                          why=(f"{len(toxic)} debt(s) cost {D.HIGH_INTEREST_APR * 100:.0f}% or more (worst: {worst.name} at "
                               f"{worst.apr * 100:.1f}%). Paying them off is a guaranteed return. This amount clears about "
                               f"${bal:,.0f} over 12 months, on top of minimum payments.")))
    else:
        steps.append(Step("debt", "Pay down high-interest debt", "Household", 0.0, None, 0.0, status="not_eligible",
                          link_category="debt", why=f"No debts at {D.HIGH_INTEREST_APR * 100:.0f}% APR or more."))

    # 3 ── HSA
    ages = [e.age for e in inp.earners]
    hsa_cap = tax.hsa_limit(year, inp.hsa_coverage, ages)
    if hsa_cap > 0:
        want = hsa_cap / MONTHS
        got = put(want)
        steps.append(Step("hsa", "Fund your HSA", "Household", got, hsa_cap, inp.current_hsa_monthly,
                          tax_saved_annual=round(got * MONTHS * saved_rate, 2), status=status_for(got, want),
                          link_category="hsa",
                          why=("Contributions are tax-deductible, grow tax-free and come out tax-free for medical costs. "
                               "Through payroll they also skip Social Security and Medicare tax.")))
    else:
        steps.append(Step("hsa", "Fund your HSA", "Household", 0.0, None, inp.current_hsa_monthly, status="not_eligible",
                          link_category="hsa", why="Needs a high-deductible health plan. Set your coverage in the tax profile if you have one."))

    # 4 ── IRA (per person limit; household pot)
    ira_steps = []
    for e in inp.earners:
        limit_full = tax.ira_limit(year, e.age)
        roth_cap = tax.roth_ira_limit(year, status, magi, e.age)
        if roth_cap > 0:
            ira_steps.append((e, "roth_ira", roth_cap, limit_full))
        else:
            ira_steps.append((e, "backdoor_roth", limit_full, limit_full))
    pooled_current = inp.current_ira_monthly
    for e, key, cap, limit_full in ira_steps:
        want = cap / MONTHS
        got = put(want)
        share = pooled_current / n
        if key == "roth_ira":
            reduced = cap < limit_full
            why = ("Roth IRA: pay tax now, grow and withdraw tax-free in retirement."
                   + (f" Your income reduces your limit to ${cap:,.0f} (full limit ${limit_full:,.0f})." if reduced else ""))
            steps.append(Step("roth_ira", "Fund a Roth IRA", e.name, got, cap, share, status=status_for(got, want),
                              link_category="retirement", why=why))
        else:
            steps.append(Step("backdoor_roth", "Backdoor Roth IRA", e.name, got, cap, share, status=status_for(got, want),
                              link_category="retirement",
                              why=("Your income is above the direct Roth IRA limit. A backdoor Roth (contribute to a traditional IRA "
                                   "without a deduction, then convert) is the usual route, but the pro-rata rule applies if you hold "
                                   "other pre-tax IRA money. Check with a tax professional first.")))

    # 5 ── max the workplace plan
    for e in inp.earners:
        if not e.has_workplace_plan:
            steps.append(Step("k401", "Max out your 401(k)/403(b)", e.name, 0.0, None, 0.0, status="not_eligible",
                              link_category="retirement", why="No workplace plan marked for this person."))
            continue
        limit = tax.k401_limit(year, e.age)
        room = max(limit - k401_used.get(e.name, 0.0) * MONTHS, 0.0)
        got = put(room / MONTHS)
        pre_tax = mrate >= 0.24
        saved = round(got * MONTHS * saved_rate, 2) if pre_tax else 0.0
        steps.append(Step("k401", "Max out your 401(k)/403(b)", e.name, got, limit - k401_used.get(e.name, 0.0) * MONTHS,
                          max(e.current_deferral_monthly - k401_used.get(e.name, 0.0), 0.0), tax_saved_annual=saved,
                          status=status_for(got, room / MONTHS), link_category="retirement",
                          why=(f"The {year} limit is ${limit:,.0f} per person"
                               + (" (includes catch-up)" if limit > tax.k401_limit(year, None) else "")
                               + (". At your tax bracket, choose traditional (pre-tax): the deduction is worth more now."
                                  if pre_tax else ". At your tax bracket, choose Roth (after-tax) if your plan offers it: you pay "
                                  "a low rate now and withdraw tax-free later; otherwise traditional is fine."))))

    # 6 ── taxable
    got = left
    steps.append(Step("taxable", "Taxable brokerage account", "Household", got, None, 0.0,
                      status="skipped" if got <= 0 else "funded", link_category="brokerage",
                      why="No limits and no special tax treatment, but full flexibility. Use it for whatever the accounts above can't hold."))
    left = 0.0

    unallocated = 0.0                   # the taxable account takes whatever the accounts above can't hold
    if inp.monthly_to_allocate <= 0:
        notes.append("Enter an amount you can save each month to see how it would be split.")
    notes.append("After-tax (mega-backdoor) 401(k) contributions, up to the plan-wide limit of "
                 f"${tax.year_data(year)['annual_additions_limit']:,.0f}, exist only if your plan allows them. Ask your plan administrator.")
    return CascadeResult(steps, round(inp.monthly_to_allocate - unallocated, 2), unallocated, year, mrate, round(magi, 2), notes)
