"""kelly assumptions (Step 10)

One optional row per plan holding the user's own expected return, volatility and risk-free rate for the Kelly
suggestion. NULL means "use the sourced default". Nothing existing is changed, so no score moves.

Revision ID: 0008
Revises: 0007
"""
from alembic import op
import sqlalchemy as sa

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

RATE = sa.Numeric(precision=7, scale=4, asdecimal=False)


def upgrade() -> None:
    op.create_table(
        "kelly_assumptions",
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("equity_return", RATE, nullable=True),
        sa.Column("equity_volatility", RATE, nullable=True),
        sa.Column("risk_free_rate", RATE, nullable=True),
        sa.CheckConstraint("equity_return IS NULL OR (equity_return >= 0 AND equity_return <= 0.5)",
                           name=op.f("ck_kelly_assumptions_return_valid")),
        sa.CheckConstraint("equity_volatility IS NULL OR (equity_volatility >= 0.02 AND equity_volatility <= 1)",
                           name=op.f("ck_kelly_assumptions_vol_valid")),
        sa.CheckConstraint("risk_free_rate IS NULL OR (risk_free_rate >= 0 AND risk_free_rate <= 0.2)",
                           name=op.f("ck_kelly_assumptions_rf_valid")),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolios.id"], name=op.f("fk_kelly_assumptions_portfolio_id_portfolios"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("portfolio_id", name=op.f("pk_kelly_assumptions")),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "kelly_assumptions" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_table("kelly_assumptions")
