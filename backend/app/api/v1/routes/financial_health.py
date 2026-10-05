from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.schemas.financial_health import FinancialHealthRequest, FinancialHealthResponse
from app.financial_engine.financial_health import calculate_financial_health
from app.services.financial_health_service import evaluate_user_financial_health_from_db
# from app.db.session import get_db

router = APIRouter(prefix="/financial-health", tags=["Financial Health"])

@router.post("/analyze", response_model=FinancialHealthResponse)
def analyze_direct_payload(payload: FinancialHealthRequest):
    """Calculates financial health metrics directly from client JSON input."""
    profile_dict = payload.model_dump()
    results = calculate_financial_health(profile_dict)
    return results

@router.get("/users/{user_id}", response_model=FinancialHealthResponse)
def analyze_user_from_db(user_id: int, db: Session = Depends(get_db)):
    try:
        return evaluate_user_financial_health_from_db(db, user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))