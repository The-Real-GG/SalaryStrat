"""score methods (Step 9)

* users.preferred_score: which score the dashboard shows first (default 'salarystrat').
* analysis_snapshots.method: 'salarystrat' for every existing row, so current history is unchanged;
  new 'benchmark' rows never mix into it.
* wellbeing_responses: completed CFPB Financial Well-Being questionnaires.

Revision ID: 0007
Revises: 0006
"""
from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # `users` is the parent of every other table. SQLite can only add a CHECK by rebuilding the table, and
    # rebuilding a parent with foreign keys on would cascade-delete every child row, so there the column is
    # added plainly (the repository validates the value); PostgreSQL gets the real constraint.
    op.add_column("users", sa.Column("preferred_score", sa.String(length=16), nullable=False, server_default="salarystrat"))
    if op.get_bind().dialect.name != "sqlite":
        op.create_check_constraint(op.f("ck_users_preferred_score_valid"), "users",
                                   "preferred_score IN ('salarystrat','benchmark','cfpb')")
    with op.batch_alter_table("analysis_snapshots") as batch:
        batch.add_column(sa.Column("method", sa.String(length=16), nullable=False, server_default="salarystrat"))
        batch.create_check_constraint(op.f("ck_analysis_snapshots_method_valid"), "method IN ('salarystrat','benchmark')")
    op.create_table(
        "wellbeing_responses",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("answers", sa.JSON(), nullable=False),
        sa.Column("age_group", sa.String(length=8), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.CheckConstraint("total >= 0 AND total <= 40 AND score >= 0 AND score <= 100",
                           name=op.f("ck_wellbeing_responses_range_valid")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_wellbeing_responses_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_wellbeing_responses")),
    )
    op.create_index(op.f("ix_wellbeing_responses_user_id"), "wellbeing_responses", ["user_id"], unique=False)
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "wellbeing_responses" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_index(op.f("ix_wellbeing_responses_user_id"), table_name="wellbeing_responses")
    op.drop_table("wellbeing_responses")
    with op.batch_alter_table("analysis_snapshots") as batch:
        batch.drop_constraint(op.f("ck_analysis_snapshots_method_valid"), type_="check")
        batch.drop_column("method")
    if op.get_bind().dialect.name != "sqlite":
        op.drop_constraint(op.f("ck_users_preferred_score_valid"), "users", type_="check")
    op.drop_column("users", "preferred_score")
