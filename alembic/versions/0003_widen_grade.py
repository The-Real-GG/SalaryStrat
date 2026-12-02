"""widen analysis_snapshots.grade (VARCHAR(8) -> VARCHAR(32))

The grade "Excellent" has 9 characters, so on PostgreSQL (which enforces VARCHAR lengths, unlike SQLite) saving an
analysis for anyone scoring 90+ failed and the dashboard crashed.

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("analysis_snapshots") as batch:
        batch.alter_column("grade", existing_type=sa.String(8), type_=sa.String(32), existing_nullable=True)


def downgrade() -> None:
    op.execute("UPDATE analysis_snapshots SET grade = substr(grade, 1, 8)")      # so the narrower column can hold it
    with op.batch_alter_table("analysis_snapshots") as batch:
        batch.alter_column("grade", existing_type=sa.String(32), type_=sa.String(8), existing_nullable=True)
