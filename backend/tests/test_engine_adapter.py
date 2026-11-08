"""Adapter tests. Expected numbers are worked out by hand from the demo data in scripts/seed.py."""
import json

import pytest

from backend.app.repositories import portfolio_repository as pr
from backend.app.scripts.seed import seed_demo
from backend.app.services import engine_adapter as adapter
from backend.app.services.analysis_service import json_safe


@pytest.fixture()
def demo(db):
    uid, pid = seed_demo(db)
    return uid, pid, pr.load_full_portfolio(db, uid, pid)


def test_demo_payload_matches_hand_calculation(demo):
    _, _, p = demo
    payload, notes = adapter.portfolio_to_engine_payload(p)
    # income: net 5600 + other 200; gross 7500*12 + 5000 bonus
    assert payload["net_monthly_income"] == 5800
    assert payload["annual_gross_income"] == 95000
    # expenses 650+450+650+220+300+150+0+250+60+200 = 2930, plus debt payments 120+340+1450 = 1910
    assert payload["monthly_expenses"] == 2930 + 1910
    # essential 650+450+650+220+300+150 = 2420, plus the same 1910 debt payments
    assert payload["essential_monthly_expenses"] == 2420 + 1910
    assert payload["current_liquid_savings"] == 12500
    assert payload["consumer_debt"] == 4200 + 11500
    assert payload["mortgage_balance"] == 215000
    assert payload["age"] == 32 and payload["risk_tolerance"] == "MODERATE"
    assert payload["job_stability"] == "STABLE"                   # job_stability "high"
    assert payload["num_dependents"] == 1 and payload["target_retirement_age"] == 65
    assert payload["existing_life_coverage"] == 150000
    assert payload["health_max_out_of_pocket"] == 2500            # deductible on the health policy
    assert payload["liquid_health_reserves"] == 2800              # HSA balance
    assert payload["existing_monthly_disability_benefit"] == 0
    assert payload["education_fund_goal"] == 0                    # the only goal is housing
    assert payload["target_emergency_months"] is None             # automatic (the seed leaves it unset)
    assert payload["has_health_coverage"] is True


def test_demo_payload_lists(demo):
    _, _, p = demo
    payload, notes = adapter.portfolio_to_engine_payload(p)
    assert [d["name"] for d in payload["debts"]] == ["Visa", "Car loan", "Mortgage"]
    assert payload["debts"][0]["apr"] == 0.2399 and payload["debts"][0]["minimum_payment"] == 120
    # only the 401(k) is a retirement account (HSA and brokerage are not), with the match terms intact
    assert [a["name"] for a in payload["retirement_accounts"]] == ["Employer 401(k)"]
    acct = payload["retirement_accounts"][0]
    assert (acct["current_balance"], acct["monthly_contribution"]) == (42000, 450)
    assert (acct["employer_match_rate"], acct["employer_match_cap"]) == (0.5, 0.06)
    # pre-tax categories are translated to the engine's vocabulary
    assert {c["name"]: c["category"] for c in payload["pre_tax_contributions"]} == {
        "401(k) deferral": "401K", "HSA": "HSA"}
    # holdings come from the 401(k); the brokerage and HSA have neither holdings nor allocation
    assert len(payload["investment_holdings"]) == 3
    assert any(h["is_employer_stock"] for h in payload["investment_holdings"])
    flags = {h["name"]: h["is_diversified"] for h in payload["investment_holdings"]}
    assert flags == {"Total US Market Index": True, "Employer stock": False, "Bond index": True}
    assert any("Brokerage" in n for n in notes) and any("Health Savings" in n for n in notes)


def test_payload_is_accepted_by_the_engine(demo):
    from backend.app.financial_engine.financial_health import calculate_financial_health
    _, _, p = demo
    payload, _ = adapter.portfolio_to_engine_payload(p)
    report = calculate_financial_health(payload)
    assert set(report["health_summary"]["sub_scores"]) == {
        "emergency", "debt", "savings", "retirement", "insurance", "investment"}


def test_overview_totals(demo):
    _, _, p = demo
    o = adapter.portfolio_overview(p)
    assert o["total_cash"] == 12500 and o["total_investments"] == 42000 + 2800 + 6000
    assert o["total_other_assets"] == 310000
    assert o["total_debt"] == 4200 + 11500 + 215000
    assert o["net_worth"] == o["total_assets"] - o["total_debt"]
    assert o["monthly_surplus"] == 5800 - 2930 - 1910


def test_job_stability_mapping(db, alice):
    p = pr.create_portfolio(db, alice.id)
    full = lambda: pr.load_full_portfolio(db, alice.id, p.id)
    for stability, expected in [("high", "STABLE"), ("medium", "VARIABLE"), ("low", "FREELANCE")]:
        pr.update_portfolio(db, alice.id, p.id, job_stability=stability)
        assert adapter.portfolio_to_engine_payload(full())[0]["job_stability"] == expected
    pr.update_portfolio(db, alice.id, p.id, job_stability="high", employment_status="self_employed")
    assert adapter.portfolio_to_engine_payload(full())[0]["job_stability"] == "FREELANCE"


def test_allocation_is_split_into_engine_categories(db, alice):
    p = pr.create_portfolio(db, alice.id)
    pr.add_item(db, alice.id, p.id, "investment_account", name="Fund", account_type="TAXABLE", balance=10000,
                allocation={"us_stocks": 0.5, "international_stocks": 0.2, "bonds": 0.2, "cash": 0.1})
    payload, notes = adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, p.id))
    by_cat = {}
    for h in payload["investment_holdings"]:
        by_cat[h["category"]] = by_cat.get(h["category"], 0) + h["value"]
    assert by_cat == {"EQUITIES": 7000, "FIXED_INCOME": 2000, "CASH": 1000} and notes == []
    assert all(h["is_diversified"] for h in payload["investment_holdings"])   # asset-class buckets


def test_zero_pre_tax_amounts_are_skipped_and_other_categories_map(db, alice):
    p = pr.create_portfolio(db, alice.id)
    pr.add_item(db, alice.id, p.id, "pre_tax_contribution", name="Zero", monthly_amount=0)
    pr.add_item(db, alice.id, p.id, "pre_tax_contribution", name="Commuter", monthly_amount=50, category="commuter")
    pr.add_item(db, alice.id, p.id, "pre_tax_contribution", name="FSA", monthly_amount=40, category="fsa")
    payload, _ = adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, p.id))
    assert {c["name"]: c["category"] for c in payload["pre_tax_contributions"]} == {"Commuter": "OTHER", "FSA": "FSA"}


def test_essential_override_and_education_goal(db, alice):
    p = pr.create_portfolio(db, alice.id)
    pr.upsert_expenses(db, alice.id, p.id, housing=1000, food=500, essential_monthly=1200)
    pr.add_item(db, alice.id, p.id, "goal", name="College", target_amount=50000, current_amount=8000,
                category="Education")
    payload, _ = adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, alice.id, p.id))
    assert payload["essential_monthly_expenses"] == 1200 and payload["monthly_expenses"] == 1500
    assert payload["education_fund_goal"] == 42000


def test_readiness_problems(db, alice):
    p = pr.create_portfolio(db, alice.id)
    fields = {x["field"] for x in adapter.readiness_problems(pr.load_full_portfolio(db, alice.id, p.id))}
    assert fields == {"age", "gross_monthly_income", "net_monthly_income", "expenses"}
    from backend.app.repositories import user_repository as users
    users.update_profile(db, alice.id, age=30)
    pr.upsert_income(db, alice.id, p.id, gross_monthly_income=5000, net_monthly_income=3800)
    pr.upsert_expenses(db, alice.id, p.id, food=400)
    assert adapter.readiness_problems(pr.load_full_portfolio(db, alice.id, p.id)) == []


def test_json_safe_removes_infinity_and_nan():
    messy = {"a": float("inf"), "b": [1.5, float("nan"), {"c": float("-inf")}], "d": (1, 2)}
    clean = json_safe(messy)
    assert clean == {"a": None, "b": [1.5, None, {"c": None}], "d": [1, 2]}
    json.dumps(clean, allow_nan=False)           # would raise if any inf/nan survived


def test_emergency_target_automatic_vs_explicit(db, alice):
    p = pr.create_portfolio(db, alice.id)
    load = lambda: pr.load_full_portfolio(db, alice.id, p.id)
    assert adapter.portfolio_to_engine_payload(load())[0]["target_emergency_months"] is None
    pr.update_portfolio(db, alice.id, p.id, target_emergency_months=4)
    assert adapter.portfolio_to_engine_payload(load())[0]["target_emergency_months"] == 4
    pr.update_portfolio(db, alice.id, p.id, target_emergency_months=None)       # back to automatic
    assert adapter.portfolio_to_engine_payload(load())[0]["target_emergency_months"] is None


def test_no_health_policy_means_uninsured(db, alice):
    p = pr.create_portfolio(db, alice.id)
    load = lambda: pr.load_full_portfolio(db, alice.id, p.id)
    assert adapter.portfolio_to_engine_payload(load())[0]["has_health_coverage"] is False
    pr.add_item(db, alice.id, p.id, "insurance_policy", name="PPO", insurance_type="health", deductible=1000)
    assert adapter.portfolio_to_engine_payload(load())[0]["has_health_coverage"] is True
