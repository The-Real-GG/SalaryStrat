from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.configuration.database import Base
from backend.app.models.types import Money
from backend.app.models.user import utcnow


class AnalysisSnapshot(Base):
    """A saved run of the financial engine; lets the dashboard show score history."""
    __tablename__ = "analysis_snapshots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"),
                                              nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    composite_score: Mapped[float | None] = mapped_column(Money)
    grade: Mapped[str | None] = mapped_column(String(32))   # "Excellent" is 9 characters; was String(8)
    primary_bottleneck: Mapped[str | None] = mapped_column(String(120))
    input_json: Mapped[dict | None] = mapped_column(JSON)
    result_json: Mapped[dict | None] = mapped_column(JSON)
    recommendations_json: Mapped[list | None] = mapped_column(JSON)
    portfolio = relationship("Portfolio", back_populates="analysis_snapshots")
