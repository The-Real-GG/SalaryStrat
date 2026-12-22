"""forecast assumptions (Step 12)

One optional row per plan holding the person's own settings for the Monte Carlo net-worth forecast (market numbers,
contribution, retirement age, and so on). NULL means "use the plan's value or the sourced default". Nothing existing is
changed, so no score moves.

Revision ID: 0010
Revises: 0009
"""
from alembic import op
import sqlalchemy as sa

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

RATE = sa.Numeric(precision=7, scale=4, asdecimal=False)
MONEY = sa.Numeric(precision=14, scale=2, asdecimal=False)


def _ck(expr: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(expr, name=op.f(f"ck_forecast_assumptions_{name}"))


def upgrade() -> None:
    op.create_table(
        "forecast_assumptions",
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("stock_return", RATE, nullable=True),
        sa.Column("stock_volatility", RATE, nullable=True),
        sa.Column("bond_return", RATE, nullable=True),
        sa.Column("bond_volatility", RATE, nullable=True),
        sa.Column("stock_bond_correlation", RATE, nullable=True),
        sa.Column("inflation", RATE, nullable=True),
        sa.Column("cash_rate", RATE, nullable=True),
        sa.Column("equity_share", RATE, nullable=True),
        sa.Column("monthly_contribution", MONEY, nullable=True),
        sa.Column("other_retirement_income", MONEY, nullable=True),
        sa.Column("retirement_age", sa.Integer(), nullable=True),
        sa.Column("end_age", sa.Integer(), nullable=True),
        sa.Column("method", sa.String(length=16), nullable=True),
        sa.Column("redirect_debt_payments", sa.Boolean(), nullable=True),
        _ck("stock_return IS NULL OR (stock_return >= 0 AND stock_return <= 0.3)", "stock_return_valid"),
        _ck("stock_volatility IS NULL OR (stock_volatility >= 0 AND stock_volatility <= 0.8)", "stock_vol_valid"),
        _ck("bond_return IS NULL OR (bond_return >= 0 AND bond_return <= 0.2)", "bond_return_valid"),
        _ck("bond_volatility IS NULL OR (bond_volatility >= 0 AND bond_volatility <= 0.5)", "bond_vol_valid"),
        _ck("stock_bond_correlation IS NULL OR (stock_bond_correlation >= -1 AND stock_bond_correlation <= 1)", "corr_valid"),
        _ck("inflation IS NULL OR (inflation >= 0 AND inflation <= 0.15)", "inflation_valid"),
        _ck("cash_rate IS NULL OR (cash_rate >= 0 AND cash_rate <= 0.2)", "cash_rate_valid"),
        _ck("equity_share IS NULL OR (equity_share >= 0 AND equity_share <= 1)", "equity_share_valid"),
        _ck("monthly_contribution IS NULL OR monthly_contribution >= 0", "contribution_nonneg"),
        _ck("other_retirement_income IS NULL OR other_retirement_income >= 0", "other_income_nonneg"),
        _ck("retirement_age IS NULL OR (retirement_age >= 0 AND retirement_age <= 110)", "retirement_age_valid"),
        _ck("end_age IS NULL OR (end_age >= 1 AND end_age <= 110)", "end_age_valid"),
        _ck("method IS NULL OR method IN ('parametric','history')", "method_valid"),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolios.id"], name=op.f("fk_forecast_assumptions_portfolio_id_portfolios"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("portfolio_id", name=op.f("pk_forecast_assumptions")),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "forecast_assumptions" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_table("forecast_assumptions")
