"""
Regression tests for the "Excellent" crash. SQLite never enforces VARCHAR lengths but PostgreSQL does, so these
tests compare string lengths to the column definitions directly (they fail on SQLite too if a column is too small).
"""
import pytest
from sqlalchemy.exc import DataError

from backend.app.financial_engine.financial_health import CATEGORY_NAMES, get_health_grade
from backend.app.models import (Asset, CashAccount, Debt, Goal, InsurancePolicy, InvestmentAccount,
                                InvestmentHolding, Portfolio, PreTaxContribution)
from backend.app.models import choices as C
from backend.app.models.analysis import AnalysisSnapshot
from backend.app.repositories import analysis_repository as snapshots
from backend.app.repositories import portfolio_repository as pr
from backend.app.scripts.seed import seed_demo
from backend.app.services import analysis_service as svc


def limit(model, column):
    return model.__table__.columns[column].type.length


def make_excellent(db):
    """A well-off, well-insured, debt-free profile that genuinely scores 90+ ('Excellent')."""
    uid, pid = seed_demo(db)
    pr.upsert_income(db, uid, pid, gross_monthly_income=20000, net_monthly_income=15000, annual_bonus=0)
    pr.upsert_expenses(db, uid, pid, housing=1500, food=700, utilities=250, transportation=300, insurance=300)
    for debt in pr.list_items(db, uid, pid, "debt"):
        pr.delete_item(db, uid, "debt", debt.id)
    for acct in pr.list_items(db, uid, pid, "cash_account"):
        pr.update_item(db, uid, "cash_account", acct.id, balance=120000)
    for acct in pr.list_items(db, uid, pid, "investment_account"):
        if acct.account_type == "401K":
            pr.update_item(db, uid, "investment_account", acct.id, balance=2500000, monthly_contribution=1200)
    for policy in pr.list_items(db, uid, pid, "insurance_policy"):
        if policy.insurance_type == "life":
            pr.update_item(db, uid, "insurance_policy", policy.id, coverage_amount=5000000)
    pr.add_item(db, uid, pid, "insurance_policy", name="Long-term disability", insurance_type="disability", coverage_amount=12000)
    return uid, pid


def test_every_possible_grade_fits_its_column():
    grades = {get_health_grade(score / 2) for score in range(0, 201)}
    assert {"Excellent", "Good", "Fair", "At Risk"} <= grades
    assert max(len(g) for g in grades) <= limit(AnalysisSnapshot, "grade")
    assert limit(AnalysisSnapshot, "grade") >= 32


def test_every_bottleneck_name_fits_its_column():
    assert max(len(name) for name in CATEGORY_NAMES.values()) <= limit(AnalysisSnapshot, "primary_bottleneck")


@pytest.mark.parametrize("choices,model,column", [
    (C.CASH_ACCOUNT_CHOICES, CashAccount, "account_type"), (C.CASH_PURPOSE_CHOICES, CashAccount, "purpose"),
    (C.DEBT_CHOICES, Debt, "debt_type"), (C.INVESTMENT_ACCOUNT_CHOICES, InvestmentAccount, "account_type"),
    (C.HOLDING_CHOICES, InvestmentHolding, "category"), (C.INSURANCE_CHOICES, InsurancePolicy, "insurance_type"),
    (C.PREMIUM_FREQUENCY_CHOICES, InsurancePolicy, "premium_frequency"), (C.PRETAX_CHOICES, PreTaxContribution, "category"),
    (C.ASSET_CHOICES, Asset, "asset_type"), (C.GOAL_CHOICES, Goal, "category"),
    (C.EMPLOYMENT_CHOICES, Portfolio, "employment_status"), (C.STABILITY_CHOICES, Portfolio, "job_stability"),
    (C.RISK_CHOICES, Portfolio, "risk_tolerance"),
])
def test_every_dropdown_value_fits_its_column(choices, model, column):
    assert max(len(value) for value, _ in choices) <= limit(model, column)


def test_an_excellent_score_is_saved_and_shown(db):
    """The exact case that crashed the dashboard on PostgreSQL: a grade of 'Excellent' (9 characters)."""
    uid, pid = make_excellent(db)
    result = svc.run_analysis(db, uid, pid, force=True)
    assert result.grade == "Excellent" and result.composite_score >= 90 and result.saved
    assert snapshots.latest_snapshot(db, uid, pid).grade == "Excellent"
    assert svc.get_latest_analysis(db, uid, pid).grade == "Excellent"
    assert svc.get_score_history(db, uid, pid)[-1]["grade"] == "Excellent"


def test_the_length_check_would_have_caught_the_original_bug(monkeypatch):
    """With the old 8-character column the 'every grade fits' rule fails, proving the guard works."""
    from sqlalchemy import String
    monkeypatch.setattr(AnalysisSnapshot.__table__.columns["grade"], "type", String(8))
    assert max(len(get_health_grade(score)) for score in (0, 50, 65, 80, 95)) > limit(AnalysisSnapshot, "grade")


def test_a_failed_save_still_returns_the_score_and_leaves_the_session_usable(db, monkeypatch):
    uid, pid = seed_demo(db)

    def boom(*args, **kwargs):
        raise DataError("INSERT", {}, Exception("value too long for type character varying(8)"))
    monkeypatch.setattr(snapshots, "add_snapshot", boom)
    result = svc.run_analysis(db, uid, pid, force=True)
    assert result.saved is False and result.snapshot_id is None
    assert 0 <= result.composite_score <= 100 and result.recommendations and result.sub_scores
    assert pr.get_portfolio(db, uid, pid).id == pid                  # the session still works afterwards
