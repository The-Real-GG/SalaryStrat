"""
Tax figures by tax year (Step 8). DATA ONLY: no logic, no database, no Streamlit.

Every number below was read from the source named next to it. When the IRS or SSA publishes a new year,
add one more entry to TAX_YEARS (copy the newest, change the numbers, change the URLs, add a test) and
nothing else in the app needs to change. `verified` says when a person last checked the figures against
the linked page.

Scope (deliberately small, and stated in the app):
  * federal income tax for SINGLE and MARRIED-FILING-JOINTLY filers. Head of household and married filing
    separately are not offered because their bracket tables were not read from an IRS page.
  * payroll tax (Social Security + Medicare). The 0.9% Additional Medicare tax thresholds are set by statute
    (IRC 3101(b)(2)) and are not inflation-indexed.
  * no state income tax tables: the app takes a flat state rate the user types in.
Figures are for planning, not for filing a return.
"""

FILING_STATUSES = ("single", "married_joint")
FILING_LABELS = {"single": "Single", "married_joint": "Married filing jointly"}

# Rates are the same every year in the current law (OBBBA made the TCJA rates permanent).
BRACKET_RATES = (0.10, 0.12, 0.22, 0.24, 0.32, 0.35, 0.37)

SOURCES_2026 = {
    "brackets_and_standard_deduction": "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill",
    "retirement_limits": "https://www.irs.gov/newsroom/401k-limit-increases-to-24500-for-2026-ira-limit-increases-to-7500",
    "hsa": "https://www.irs.gov/irb/2025-21_IRB",
    "social_security_wage_base": "https://www.ssa.gov/oact/cola/cbbdet.html",
}
SOURCES_2027 = {
    "brackets_and_standard_deduction": "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2027-taxpayers-continue-to-benefit-from-the-working-families-tax-cuts",
    "retirement_limits": "https://irs.gov/newsroom/401k-limit-increases-to-25500-for-2027-ira-limit-remains-7500",
    "hsa": "https://kpmg.com/us/en/taxnewsflash/news/2026/05/tnf-rev-proc-2026-24-hsa-inflation-adjusted-amounts-for-2027.html",   # IRS Rev. Proc. 2026-24 (secondary summary)
    "social_security_wage_base": "https://www.ssa.gov/news/en/cola/factsheets/2027.html",
}

TAX_YEARS = {
    2026: {
        "verified": "2026-12-19",
        "sources": SOURCES_2026,
        # Upper edge of each bracket in taxable income; the 37% bracket has no upper edge.
        "bracket_tops": {"single": (12_400, 50_400, 105_700, 201_775, 256_225, 640_600),
                         "married_joint": (24_800, 100_800, 211_400, 403_550, 512_450, 768_700)},
        "standard_deduction": {"single": 16_100, "married_joint": 32_200},
        "social_security_wage_base": 184_500,
        "k401_deferral": 24_500, "k401_catch_up": 8_000, "k401_catch_up_60_63": 11_250,
        "ira_limit": 7_500, "ira_catch_up": 1_100,
        "hsa_self": 4_400, "hsa_family": 8_750, "hsa_catch_up": 1_000,
        # (bottom, top) of the MAGI range over which the limit phases out
        "roth_phase_out": {"single": (153_000, 168_000), "married_joint": (242_000, 252_000)},
        "trad_deduction_phase_out_covered": {"single": (81_000, 91_000), "married_joint": (129_000, 149_000)},
        "trad_deduction_phase_out_spouse_covered": (242_000, 252_000),
        "annual_additions_limit": 72_000,
    },
    2027: {
        "verified": "2026-12-19",
        "sources": SOURCES_2027,
        "bracket_tops": {"single": (12_800, 52_025, 109_125, 208_325, 264_550, 661_375),
                         "married_joint": (25_600, 104_050, 218_250, 416_650, 529_100, 793_650)},
        "standard_deduction": {"single": 16_600, "married_joint": 33_200},
        "social_security_wage_base": 192_300,
        "k401_deferral": 25_500, "k401_catch_up": 8_500, "k401_catch_up_60_63": 11_750,
        "ira_limit": 7_500, "ira_catch_up": 1_100,
        "hsa_self": 4_500, "hsa_family": 9_000, "hsa_catch_up": 1_000,
        "roth_phase_out": {"single": (158_000, 173_000), "married_joint": (250_000, 260_000)},
        "trad_deduction_phase_out_covered": {"single": (83_000, 93_000), "married_joint": (133_000, 153_000)},
        "trad_deduction_phase_out_spouse_covered": (250_000, 260_000),
        "annual_additions_limit": 75_000,
    },
}

# Same in every year above (statutory rates).
SOCIAL_SECURITY_RATE = 0.062
MEDICARE_RATE = 0.0145
ADDITIONAL_MEDICARE_RATE = 0.009
ADDITIONAL_MEDICARE_THRESHOLD = {"single": 200_000, "married_joint": 250_000}
HIGH_INTEREST_APR = 0.08           # debts at or above this are paid down before investing (matches debt_analysis)
