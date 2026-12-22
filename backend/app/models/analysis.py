from datetime import date, datetime

from sqlalchemy import JSON, CheckConstraint, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.configuration.database import Base
from backend.app.models.types import Money
from backend.app.models.user import utcnow


class AnalysisSnapshot(Base):
    """A saved run of the financial engine; lets the dashboard show score history."""
    __tablename__ = "analysis_snapshots"
    __table_args__ = (CheckConstraint("method IN ('salarystrat','benchmark')", name="method_valid"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"),
                                              nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    # which scoring method produced this row; histories never mix methods (Step 9)
    method: Mapped[str] = mapped_column(String(16), nullable=False, default="salarystrat", server_default="salarystrat")
    composite_score: Mapped[float | None] = mapped_column(Money)
    grade: Mapped[str | None] = mapped_column(String(32))   # "Excellent" is 9 characters; was String(8)
    primary_bottleneck: Mapped[str | None] = mapped_column(String(120))
    input_json: Mapped[dict | None] = mapped_column(JSON)
    result_json: Mapped[dict | None] = mapped_column(JSON)
    recommendations_json: Mapped[list | None] = mapped_column(JSON)
    portfolio = relationship("Portfolio", back_populates="analysis_snapshots")


class WellbeingResponse(Base):
    """One completed CFPB Financial Well-Being questionnaire (Step 9). Belongs to the person, not a plan."""
    __tablename__ = "wellbeing_responses"
    __table_args__ = (CheckConstraint("total >= 0 AND total <= 40 AND score >= 0 AND score <= 100", name="range_valid"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    answers: Mapped[list] = mapped_column(JSON, nullable=False)     # ten answer positions, 0 = first label shown
    age_group: Mapped[str] = mapped_column(String(8), nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)


class AgentUsage(Base):
    """How many AI-assistant questions a person asked on one UTC day (Step 11). Only counts: no question text is stored."""
    __tablename__ = "agent_usage"
    __table_args__ = (CheckConstraint("questions >= 0 AND tokens >= 0", name="counts_nonneg"),)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    questions: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class LessonProgress(Base):
    """One lesson a person has finished on the Learn roadmap (Step 14). Only progress is stored, never answers."""
    __tablename__ = "lesson_progress"
    __table_args__ = (CheckConstraint("best_score >= 0 AND best_score <= 100 AND attempts >= 1 AND xp >= 0",
                                      name="values_valid"),)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    lesson_id: Mapped[str] = mapped_column(String(60), primary_key=True)
    best_score: Mapped[int] = mapped_column(Integer, nullable=False)          # percent of questions answered right first time
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    xp: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")   # points earned, once per lesson
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
