from fastapi.testclient import TestClient
from app.main import app  # main entry point for shrikar's fastAPI

client = TestClient(app)


def test_financial_health_endpoint():
    payload = {
        "age": 30,
        "net_monthly_income": 5000.0,
        "monthly_expenses": 3000.0,
        "annual_gross_income": 80000.0,
        "current_liquid_savings": 15000.0,
        "pre_tax_contributions": [],
        "retirement_accounts": [],
        "investment_holdings": []
    }

    response = client.post("/financial-health/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "health_summary" in data
    assert 0 <= data["health_summary"]["composite_score"] <= 100