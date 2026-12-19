"""income earners: single and dual-income households (Step 6)

* new table income_earners (one row per person who earns, position 1 = plan owner, 2 = partner)
* income.household_type ('single' | 'dual')
* data migration: every existing plan that already has income entered gets its first earner,
  built from the old household totals, so nothing a user typed is lost or changes the score.

Revision ID: 0004
Revises: 0003
"""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "income_earners",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("pay_amount", sa.Numeric(precision=14, scale=2, asdecimal=False), nullable=False),
        sa.Column("pay_basis", sa.String(length=16), nullable=False),
        sa.Column("hours_per_week", sa.Numeric(precision=7, scale=4, asdecimal=False), nullable=False, server_default="40"),
        sa.Column("weeks_per_year", sa.Numeric(precision=7, scale=4, asdecimal=False), nullable=False, server_default="52"),
        sa.Column("annual_bonus", sa.Numeric(precision=14, scale=2, asdecimal=False), nullable=False),
        sa.Column("take_home_monthly", sa.Numeric(precision=14, scale=2, asdecimal=False), nullable=True),
        sa.CheckConstraint("position IN (1,2)", name=op.f("ck_income_earners_position_valid")),
        sa.CheckConstraint("pay_amount >= 0 AND annual_bonus >= 0 AND (take_home_monthly IS NULL OR take_home_monthly >= 0)",
                           name=op.f("ck_income_earners_nonneg")),
        sa.CheckConstraint("pay_basis IN ('year','month','semimonthly','biweekly','week','hour')",
                           name=op.f("ck_income_earners_pay_basis_valid")),
        sa.CheckConstraint("hours_per_week > 0 AND hours_per_week <= 100 AND weeks_per_year > 0 AND weeks_per_year <= 52",
                           name=op.f("ck_income_earners_schedule_valid")),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolios.id"], name=op.f("fk_income_earners_portfolio_id_portfolios"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_income_earners")),
        sa.UniqueConstraint("portfolio_id", "position", name="uq_income_earners_portfolio_position"),
    )
    op.create_index(op.f("ix_income_earners_portfolio_id"), "income_earners", ["portfolio_id"], unique=False)

    with op.batch_alter_table("income") as batch:
        batch.add_column(sa.Column("household_type", sa.String(length=8), nullable=False, server_default="single"))
        batch.create_check_constraint(op.f("ck_income_household_type_valid"), "household_type IN ('single','dual')")

    bind = op.get_bind()
    rows = bind.execute(sa.text(
        "SELECT portfolio_id, gross_monthly_income, net_monthly_income, annual_bonus FROM income "
        "WHERE gross_monthly_income > 0 OR net_monthly_income > 0")).fetchall()
    for portfolio_id, gross, net, bonus in rows:
        bind.execute(sa.text(
            "INSERT INTO income_earners (portfolio_id, position, label, pay_amount, pay_basis, hours_per_week, "
            "weeks_per_year, annual_bonus, take_home_monthly) "
            "VALUES (:pid, 1, '', :gross, 'month', 40, 52, :bonus, :net)"),
            {"pid": portfolio_id, "gross": gross, "bonus": bonus, "net": net if net and net > 0 else None})

    # Same protection as every other table (see 0001): block Supabase's public REST API.
    if bind.dialect.name == "postgresql":
        op.execute('ALTER TABLE "income_earners" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    with op.batch_alter_table("income") as batch:
        batch.drop_constraint(op.f("ck_income_household_type_valid"), type_="check")
        batch.drop_column("household_type")
    op.drop_index(op.f("ix_income_earners_portfolio_id"), table_name="income_earners")
    op.drop_table("income_earners")
