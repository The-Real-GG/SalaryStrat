"""budget: expense line items and split targets (Step 7)

* new table expense_items (one row per budget line: name, category, need/want, fixed/flexible, amount, frequency)
* expenses.target_needs_pct / target_wants_pct / target_savings_pct (default 50 / 30 / 20)
* data migration: each non-zero spending box a user already filled in becomes one monthly line item, tagged
  so that "needs" equals exactly what the engine already counted as essential (housing, transportation, food,
  utilities, insurance, healthcare). Nothing changes in anyone's score.

Revision ID: 0005
Revises: 0004
"""
from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

# category -> (display name, bucket, kind). Needs = the engine's long-standing "essential" categories.
LEGACY = {
    "housing": ("Housing", "need", "fixed"), "transportation": ("Transportation", "need", "flexible"),
    "food": ("Food & groceries", "need", "flexible"), "utilities": ("Utilities & phone", "need", "fixed"),
    "insurance": ("Insurance premiums", "need", "fixed"), "healthcare": ("Healthcare out-of-pocket", "need", "flexible"),
    "education": ("Education & childcare", "want", "fixed"), "entertainment": ("Entertainment & dining out", "want", "flexible"),
    "subscriptions": ("Subscriptions", "want", "fixed"), "other": ("Everything else", "want", "flexible"),
}
MONEY = sa.Numeric(precision=14, scale=2, asdecimal=False)
RATE = sa.Numeric(precision=7, scale=4, asdecimal=False)


def upgrade() -> None:
    op.create_table(
        "expense_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("bucket", sa.String(length=8), nullable=False),
        sa.Column("kind", sa.String(length=10), nullable=False),
        sa.Column("amount", MONEY, nullable=False),
        sa.Column("frequency", sa.String(length=12), nullable=False),
        sa.CheckConstraint("amount >= 0", name=op.f("ck_expense_items_nonneg")),
        sa.CheckConstraint("bucket IN ('need','want')", name=op.f("ck_expense_items_bucket_valid")),
        sa.CheckConstraint("kind IN ('fixed','flexible')", name=op.f("ck_expense_items_kind_valid")),
        sa.CheckConstraint("frequency IN ('weekly','biweekly','monthly','quarterly','semiannual','annual')",
                           name=op.f("ck_expense_items_frequency_valid")),
        sa.CheckConstraint("category IN ('housing','transportation','food','utilities','insurance','healthcare',"
                           "'education','entertainment','subscriptions','other')",
                           name=op.f("ck_expense_items_category_valid")),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolios.id"], name=op.f("fk_expense_items_portfolio_id_portfolios"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_expense_items")),
    )
    op.create_index(op.f("ix_expense_items_portfolio_id"), "expense_items", ["portfolio_id"], unique=False)

    with op.batch_alter_table("expenses") as batch:
        batch.add_column(sa.Column("target_needs_pct", RATE, nullable=False, server_default="0.5"))
        batch.add_column(sa.Column("target_wants_pct", RATE, nullable=False, server_default="0.3"))
        batch.add_column(sa.Column("target_savings_pct", RATE, nullable=False, server_default="0.2"))
        batch.create_check_constraint(
            op.f("ck_expenses_targets_valid"),
            "target_needs_pct >= 0 AND target_wants_pct >= 0 AND target_savings_pct >= 0 "
            "AND ABS(target_needs_pct + target_wants_pct + target_savings_pct - 1) < 0.0005")

    bind = op.get_bind()
    columns = ", ".join(["portfolio_id"] + list(LEGACY))
    for row in bind.execute(sa.text(f"SELECT {columns} FROM expenses")).fetchall():
        portfolio_id, amounts = row[0], dict(zip(LEGACY, row[1:]))
        for category, (name, bucket, kind) in LEGACY.items():
            amount = amounts[category]
            if amount and amount > 0:
                bind.execute(sa.text(
                    "INSERT INTO expense_items (portfolio_id, name, category, bucket, kind, amount, frequency) "
                    "VALUES (:pid, :name, :cat, :bucket, :kind, :amount, 'monthly')"),
                    {"pid": portfolio_id, "name": name, "cat": category, "bucket": bucket, "kind": kind, "amount": amount})

    if bind.dialect.name == "postgresql":
        op.execute('ALTER TABLE "expense_items" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    with op.batch_alter_table("expenses") as batch:
        batch.drop_constraint(op.f("ck_expenses_targets_valid"), type_="check")
        batch.drop_column("target_savings_pct")
        batch.drop_column("target_wants_pct")
        batch.drop_column("target_needs_pct")
    op.drop_index(op.f("ix_expense_items_portfolio_id"), table_name="expense_items")
    op.drop_table("expense_items")
