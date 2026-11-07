from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.configuration.database import Base
from backend.app.models.types import Money


class RothIRAAccount(Base):
    """
    Persistent state for the RothIRA tool (classes/roth_ira.py). `ira_type` also allows
    'traditional' (your original note: the IRA class could be non-Roth).
    ytd_contributions is stored with the tax year so it resets cleanly each January.
    """
    __tablename__ = "roth_ira_accounts"
    __table_args__ = (
        CheckConstraint("contributions_balance >= 0 AND earnings_balance >= 0 AND ytd_contributions >= 0",
                        name="nonneg"),
        CheckConstraint("ira_type IN ('roth','traditional')", name="ira_type_valid"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ira_type: Mapped[str] = mapped_column(String(16), nullable=False, default="roth")
    owner_birthdate: Mapped[date] = mapped_column(Date, nullable=False)
    open_date: Mapped[date] = mapped_column(Date, nullable=False)
    contributions_balance: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    earnings_balance: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    ytd_contributions: Mapped[float] = mapped_column(Money, nullable=False, default=0)
    ytd_year: Mapped[int | None] = mapped_column(Integer)
    user = relationship("User", back_populates="roth_iras")
