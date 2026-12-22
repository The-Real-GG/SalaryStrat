"""Dropdown lists stay consistent with validation and the engine; theme helpers are safe and correct."""
import pytest

from backend.app.models import choices as C
from backend.app.models import types as T
from backend.app.repositories.validation import ENUMS
from backend.app.scripts.seed import seed_demo
from backend.app.services import engine_adapter as adapter
from frontend import theme

ALL_LISTS = {name: getattr(C, name) for name in dir(C) if name.endswith("_CHOICES")}


@pytest.mark.parametrize("name", sorted(ALL_LISTS))
def test_each_choice_list_is_well_formed(name):
    values = [v for v, _ in ALL_LISTS[name]]
    assert len(values) == len(set(values)), "duplicate stored values"
    assert all(label.strip() for _, label in ALL_LISTS[name])
    if name not in ("HOLDING_CHOICES", "STABILITY_CHOICES", "RISK_CHOICES", "EMPLOYMENT_CHOICES", "PREMIUM_FREQUENCY_CHOICES",
                    "PAY_BASIS_CHOICES", "HOUSEHOLD_CHOICES", "HSA_COVERAGE_CHOICES", "SCORE_METHOD_CHOICES", "BUDGET_BUCKET_CHOICES", "EXPENSE_KIND_CHOICES",
                    "EXPENSE_FREQUENCY_CHOICES"):
        assert "other" in values or "OTHER" in values, "every open-ended list needs an Other"


def test_validation_sets_come_from_the_choice_lists():
    assert ENUMS[("cash_accounts", "account_type")] == C.values(C.CASH_ACCOUNT_CHOICES)
    assert ENUMS[("debts", "debt_type")] == C.values(C.DEBT_CHOICES)
    assert ENUMS[("investment_accounts", "account_type")] == C.values(C.INVESTMENT_ACCOUNT_CHOICES)
    assert ENUMS[("insurance_policies", "insurance_type")] == C.values(C.INSURANCE_CHOICES)


def test_engine_critical_values_are_preserved():
    assert C.values(C.HOLDING_CHOICES) == {"EQUITIES", "FIXED_INCOME", "CASH", "OTHER"}      # allocation engine
    assert {"mortgage", "credit_card"} <= C.values(C.DEBT_CHOICES)                           # mortgage is special-cased
    assert {"life", "disability", "health"} <= C.values(C.INSURANCE_CHOICES)
    assert {"health", "emergency"} <= C.values(C.CASH_PURPOSE_CHOICES)
    assert "education" in C.values(C.GOAL_CHOICES)
    assert C.RETIREMENT_ACCOUNT_TYPES <= C.values(C.INVESTMENT_ACCOUNT_CHOICES)
    assert "HSA" not in C.RETIREMENT_ACCOUNT_TYPES and "529" not in C.RETIREMENT_ACCOUNT_TYPES
    assert T.TAX_ADVANTAGED_TYPES >= C.RETIREMENT_ACCOUNT_TYPES | {"HSA"}


@pytest.mark.parametrize("raw,expected", [("401k", "401K"), ("403b", "401K"), ("457b", "401K"), ("hsa", "HSA"),
                                          ("fsa", "FSA"), ("dependent_care_fsa", "FSA"), ("pension", "PENSION"),
                                          ("commuter", "OTHER"), ("other", "OTHER"), ("retirement", "401K")])
def test_payroll_deduction_categories_map_to_the_engines_vocabulary(raw, expected):
    assert adapter._pre_tax_category(raw) == expected          # includes older free-text values people may have saved


def test_every_payroll_deduction_choice_maps_to_a_known_engine_category():
    for value in C.values(C.PRETAX_CHOICES):
        assert adapter._pre_tax_category(value) in {"401K", "HSA", "FSA", "PENSION", "OTHER"}


def test_new_retirement_account_types_count_as_retirement(db):
    from backend.app.repositories import portfolio_repository as pr
    uid, pid = seed_demo(db)
    pr.add_item(db, uid, pid, "investment_account", name="School 403b", account_type="403B", balance=1000)
    pr.add_item(db, uid, pid, "investment_account", name="Kid 529", account_type="529", balance=1000)
    payload, _ = adapter.portfolio_to_engine_payload(pr.load_full_portfolio(db, uid, pid))
    names = [a["name"] for a in payload["retirement_accounts"]]
    assert "School 403b" in names and "Kid 529" not in names


def test_seed_values_are_all_on_the_dropdown_lists(db):
    from backend.app.repositories import portfolio_repository as pr
    uid, pid = seed_demo(db)
    plan = pr.load_full_portfolio(db, uid, pid)
    assert {c.purpose for c in plan.cash_accounts} <= C.values(C.CASH_PURPOSE_CHOICES)
    assert {a.asset_type for a in plan.assets} <= C.values(C.ASSET_CHOICES)
    assert {g.category for g in plan.goals} <= C.values(C.GOAL_CHOICES)
    assert {p.category for p in plan.pre_tax_contributions} <= C.values(C.PRETAX_CHOICES)


# ---------------------------------------------------------------------------------- theme helpers
def test_brand_assets_are_present_and_decodable():
    for name in ("Logo.png", "Icon.png", "Google_login.png"):
        uri = theme.asset_uri(name)
        assert uri and uri.startswith("data:image/png;base64,"), f"assets/{name} is missing"
    assert theme.asset_uri("does-not-exist.png") is None


def test_names_are_split_for_the_sidebar():
    assert theme.first_last("Sam Lee") == ("Sam", "Lee")
    assert theme.first_last("Mary Jane Watson") == ("Mary", "Jane Watson")
    assert theme.first_last("Cher") == ("Cher", "")
    assert theme.first_last(None, "sam.lee@example.com") == ("Sam.Lee", "")
    assert theme.first_last("   ", None) == ("There", "")


def test_user_supplied_text_is_html_escaped():
    evil = '<script>alert(1)</script>"&'
    assert "<script>" not in theme.avatar(None, evil, 50) and "&lt;" in theme.esc(evil)
    assert "<script>" not in theme.avatar('x" onerror="alert(1)', "A", 50)
    assert "<script>" not in theme.bar(50, evil, evil)
    assert "<script>" not in theme.stat(evil, evil)


def test_bars_are_clamped_and_empty_state_has_no_fill():
    assert "width:100.0%" in theme.bar(250, "x") and "width:0.0%" in theme.bar(-5, "x")
    assert "ss-bar-fill" not in theme.bar(0, "x", empty=True) and "ss-bar-empty" in theme.bar(0, "x", empty=True)
    assert "width:100.0%" in theme.plain_bar(1000)


def test_avatar_falls_back_to_the_first_letter():
    assert ">S<" in theme.avatar(None, "sam", 80) and 'src="https://x/y.png"' in theme.avatar("https://x/y.png", "sam", 80)


def test_tab_icon_prefers_icon_app_and_falls_back(monkeypatch, tmp_path):
    assert theme.page_icon().endswith("Icon_App.png")
    (tmp_path / "Icon.png").write_bytes(b"x")
    monkeypatch.setattr(theme, "ASSETS", tmp_path)
    assert theme.page_icon().endswith("Icon.png")
    (tmp_path / "Icon.png").unlink()
    assert theme.page_icon() == "💰"


def test_sidebar_nav_has_no_emojis_and_is_centered():
    from frontend import sidebar
    assert [label for _, label in sidebar.NAV] == ["Dashboard", "My Portfolio", "Next Dollar", "Forecast", "Learn", "IRA Tracker", "Account"]
    css = theme._css()
    assert "stIconEmoji" in css and "display: none" in css and "justify-content: center !important" in css