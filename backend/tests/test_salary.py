"""Salary parsing and pay arithmetic (Step 6): pure functions, no database."""
import pytest

from backend.app.models import choices as C
from backend.app.services import salary as S
from backend.app.services.salary import SalaryParseError, parse_salary


@pytest.mark.parametrize("text, amount, basis, assumed", [
    ("$85,000", 85000, "year", True),
    ("85000", 85000, "year", True),
    ("85k", 85000, "year", True),
    ("85K/yr", 85000, "year", False),
    ("$85,000 a year", 85000, "year", False),
    ("85000 annually", 85000, "year", False),
    ("1.2m", 1_200_000, "year", True),
    ("$42.50/hr", 42.5, "hour", False),
    ("42.5 per hour", 42.5, "hour", False),
    ("$28 hourly", 28, "hour", False),
    ("$3,500 biweekly", 3500, "biweekly", False),
    ("3500 bi-weekly", 3500, "biweekly", False),
    ("every two weeks 3500", 3500, "biweekly", False),
    ("$2,500 semi-monthly", 2500, "semimonthly", False),
    ("twice a month 2500", 2500, "semimonthly", False),
    ("$7,083/mo", 7083, "month", False),
    ("7500 / month", 7500, "month", False),
    ("4000 per month gross", 4000, "month", False),
    ("1,234.56 monthly", 1234.56, "month", False),
    ("$1,600 weekly", 1600, "week", False),
    ("  $ 95 K   per year ", 95000, "year", False),
])
def test_understands_the_ways_people_write_pay(text, amount, basis, assumed):
    got = parse_salary(text)
    assert (got.amount, got.basis, got.assumed_basis) == (amount, basis, assumed)


def test_a_bare_number_uses_the_default_basis():
    got = parse_salary("4,200", default_basis="month")
    assert (got.amount, got.basis, got.assumed_basis) == (4200, "month", True)
    assert parse_salary("25", default_basis="hour").basis == "hour"
    assert parse_salary("25/hr", default_basis="year").basis == "hour"          # a typed unit always wins


@pytest.mark.parametrize("text", ["", "   ", None, "abc", "$", "-5000", "0", "$0 a year", "85-95k", "85k to 95k",
                                  "85k plus bonus", "50000 60000", "many dollars"])
def test_rejects_what_it_cannot_understand_with_a_friendly_message(text):
    with pytest.raises(SalaryParseError) as err:
        parse_salary(text)
    assert str(err.value) and "Traceback" not in str(err.value)


def test_sanity_warnings_catch_likely_mistakes():
    assert parse_salary("85").warnings and "/hr" in parse_salary("85").warnings[0]    # looks like an hourly wage
    assert not parse_salary("85/hr").warnings
    assert parse_salary("$5,000/hr").warnings


def test_unknown_default_basis_is_a_programming_error():
    with pytest.raises(ValueError):
        parse_salary("50k", default_basis="fortnight")


def test_annualising_each_basis():
    assert S.annualize(85000, "year") == 85000
    assert S.annualize(7000, "month") == 84000
    assert S.annualize(3500, "semimonthly") == 84000
    assert S.annualize(3000, "biweekly") == 78000
    assert S.annualize(1500, "week") == 78000
    assert S.annualize(25, "hour") == 52000                               # 40 h x 52 weeks
    assert S.annualize(25, "hour", hours_per_week=30, weeks_per_year=48) == 36000
    assert S.monthly(60000, "year") == 5000
    with pytest.raises(ValueError):
        S.annualize(10, "decade")


def test_pay_text_round_trips_through_the_parser():
    for amount, basis in [(85000, "year"), (42.5, "hour"), (3500, "biweekly"), (2500, "semimonthly"),
                          (7083.33, "month"), (1600, "week")]:
        text = S.format_pay(amount, basis)
        back = parse_salary(text)
        assert (back.amount, back.basis, back.assumed_basis) == (amount, basis, False), text


def test_every_choice_in_the_dropdown_is_understood_here():
    assert C.values(C.PAY_BASIS_CHOICES) == set(S.BASES) == set(S.BASIS_LABELS)


def test_take_home_estimate_is_sensible():
    assert S.estimate_take_home_monthly(0) == 0
    previous = 0
    for gross in (20_000, 40_000, 60_000, 90_000, 140_000, 250_000, 600_000, 5_000_000):
        net = S.estimate_take_home_monthly(gross, 2026)
        assert previous < net < gross / 12, gross                       # always rises, always below gross
        previous = net
    rates = [S.estimated_tax_rate(g, 2026) for g in range(0, 2_000_000, 5_000)]
    assert rates == sorted(rates) and 0.05 <= rates[0] and rates[-1] <= 0.45


def test_take_home_estimate_matches_hand_worked_2026_numbers():
    # $60,000 single, 2026: taxable 60,000 - 16,100 = 43,900 -> 10% of 12,400 + 12% of 31,500 = 1,240 + 3,780 = 5,020
    # payroll 7.65% = 4,590  ->  net 50,390 -> 4,199.17 a month
    assert S.estimate_take_home_monthly(60_000, 2026) == pytest.approx(4199.17, abs=0.01)
    # a flat 5% state rate on 60,000 takes 3,000 more
    assert S.estimate_take_home_monthly(60_000, 2026, state_rate=0.05) == pytest.approx(4199.17 - 250, abs=0.01)
