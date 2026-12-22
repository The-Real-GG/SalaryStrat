from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.configuration.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """
    One row per person. Identity comes from Google via st.login(): `auth_sub` is Google's
    stable, unique account id (the OIDC `sub` claim). No passwords are stored.
    """
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("auth_provider", "auth_sub", name="uq_users_provider_sub"),
                      CheckConstraint("preferred_score IN ('salarystrat','benchmark','cfpb')", name="preferred_score_valid"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    auth_provider: Mapped[str] = mapped_column(String(32), nullable=False, default="google")
    auth_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    name: Mapped[str | None] = mapped_column(String(255))
    avatar_url: Mapped[str | None] = mapped_column(String(1024))
    age: Mapped[int | None] = mapped_column(Integer)
    gender: Mapped[str | None] = mapped_column(String(64))
    phone: Mapped[str | None] = mapped_column(String(64))
    address: Mapped[str | None] = mapped_column(String(255))
    city: Mapped[str | None] = mapped_column(String(128))
    state: Mapped[str | None] = mapped_column(String(64))
    zip_code: Mapped[str | None] = mapped_column(String(20))
    preferred_score: Mapped[str] = mapped_column(String(16), nullable=False, default="salarystrat", server_default="salarystrat")
    agent_consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))   # agreed to share page numbers with the AI provider
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    portfolios = relationship("Portfolio", back_populates="user", cascade="all, delete-orphan",
                              passive_deletes=True)
    roth_iras = relationship("RothIRAAccount", back_populates="user", cascade="all, delete-orphan",
                             passive_deletes=True)