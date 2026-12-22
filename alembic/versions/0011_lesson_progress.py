"""lesson progress (Step 14)

One row per person per finished lesson on the Learn roadmap: best score, attempts and XP earned. Only progress is stored,
never the answers. Nothing existing is changed.

Revision ID: 0011
Revises: 0010
"""
from alembic import op
import sqlalchemy as sa

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lesson_progress",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("lesson_id", sa.String(length=60), nullable=False),
        sa.Column("best_score", sa.Integer(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("xp", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("best_score >= 0 AND best_score <= 100 AND attempts >= 1 AND xp >= 0",
                           name=op.f("ck_lesson_progress_values_valid")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_lesson_progress_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "lesson_id", name=op.f("pk_lesson_progress")),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "lesson_progress" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_table("lesson_progress")
