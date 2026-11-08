"""engine fixes: automatic emergency-fund target, diversified-holding flag

* portfolios.target_emergency_months becomes nullable. NULL means "automatic": the engine sizes the
  reserve to the user's income stability. Existing portfolios keep the number they already have.
* investment_holdings.is_diversified (default false) marks index funds / ETFs / mutual funds so
  they are not treated as single-company concentration risk.

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("portfolios") as batch:
        batch.alter_column("target_emergency_months", existing_type=sa.Numeric(7, 4, asdecimal=False),
                           nullable=True)
    with op.batch_alter_table("investment_holdings") as batch:
        batch.add_column(sa.Column("is_diversified", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    with op.batch_alter_table("investment_holdings") as batch:
        batch.drop_column("is_diversified")
    op.execute("UPDATE portfolios SET target_emergency_months = 6 WHERE target_emergency_months IS NULL")
    with op.batch_alter_table("portfolios") as batch:
        batch.alter_column("target_emergency_months", existing_type=sa.Numeric(7, 4, asdecimal=False),
                           nullable=False)
