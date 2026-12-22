"""AI assistant (Step 11)

* users.agent_consent_at: when the person agreed to share a numbers-only summary of the page with the AI provider.
* agent_usage: one row per person per UTC day counting questions (and tokens), used for the daily limit. No text is stored.

Revision ID: 0009
Revises: 0008
"""
from alembic import op
import sqlalchemy as sa

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("agent_consent_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "agent_usage",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.CheckConstraint("questions >= 0 AND tokens >= 0", name=op.f("ck_agent_usage_counts_nonneg")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_agent_usage_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "day", name=op.f("pk_agent_usage")),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "agent_usage" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_table("agent_usage")
    op.drop_column("users", "agent_consent_at")
