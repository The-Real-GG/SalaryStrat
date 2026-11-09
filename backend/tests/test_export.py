import json

from backend.app.repositories import portfolio_repository as pr
from backend.app.scripts.seed import seed_demo
from backend.app.services.export_service import export_user_data


def test_export_contains_the_users_data_and_nothing_internal(db):
    uid, _ = seed_demo(db)
    data = export_user_data(db, uid)
    text = json.dumps(data, default=str)
    plan = data["plans"][0]
    assert data["profile"]["email"] == "demo@salarystrat.example" and plan["income"]["gross_monthly_income"] == 7500
    assert len(plan["debts"]) == 3 and len(plan["investment_accounts"]) == 3 and len(data["iras"]) == 1
    assert len(plan["investment_accounts"][0]["holdings"]) == 3
    for hidden in ("auth_sub", "demo-seed-user", "password", '"user_id"', '"portfolio_id"'):
        assert hidden not in text


def test_export_never_includes_another_users_data(db, bob):
    uid, _ = seed_demo(db)
    other = pr.create_portfolio(db, bob.id, name="Bob private plan")
    pr.add_item(db, bob.id, other.id, "debt", name="Bobs secret loan", debt_type="other", balance=1, apr=0, minimum_payment=0)
    assert "Bobs secret loan" not in json.dumps(export_user_data(db, uid), default=str)
    assert [p["name"] for p in export_user_data(db, bob.id)["plans"]] == ["Bob private plan"]
