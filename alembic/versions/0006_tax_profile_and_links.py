"""tax profile + saved links (Step 8)

* tax_profiles: one optional row per plan holding the extra inputs the savings cascade needs (state rate,
  HSA coverage, ages, workplace-plan details). Nothing existing is changed, so no score moves.
* resource_links: each user's personal bookmarks to their own account sites.

Revision ID: 0006
Revises: 0005
"""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

MONEY = sa.Numeric(precision=14, scale=2, asdecimal=False)
RATE = sa.Numeric(precision=7, scale=4, asdecimal=False)


def upgrade() -> None:
    op.create_table(
        "tax_profiles",
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("tax_year", sa.Integer(), nullable=True),
        sa.Column("state_tax_rate", RATE, nullable=False, server_default="0"),
        sa.Column("hsa_coverage", sa.String(length=8), nullable=False, server_default="none"),
        sa.Column("age_1", sa.Integer(), nullable=True),
        sa.Column("age_2", sa.Integer(), nullable=True),
        sa.Column("has_plan_1", sa.Boolean(), nullable=True),
        sa.Column("has_plan_2", sa.Boolean(), nullable=True),
        sa.Column("match_rate_1", RATE, nullable=True),
        sa.Column("match_rate_2", RATE, nullable=True),
        sa.Column("match_cap_1", RATE, nullable=True),
        sa.Column("match_cap_2", RATE, nullable=True),
        sa.Column("deferral_1", MONEY, nullable=True),
        sa.Column("deferral_2", MONEY, nullable=True),
        sa.CheckConstraint("hsa_coverage IN ('none','self','family')", name=op.f("ck_tax_profiles_hsa_coverage_valid")),
        sa.CheckConstraint("state_tax_rate >= 0 AND state_tax_rate <= 0.2", name=op.f("ck_tax_profiles_state_rate_valid")),
        sa.CheckConstraint("(age_1 IS NULL OR (age_1 >= 14 AND age_1 <= 120)) AND (age_2 IS NULL OR (age_2 >= 14 AND age_2 <= 120))",
                           name=op.f("ck_tax_profiles_ages_valid")),
        sa.CheckConstraint("(match_rate_1 IS NULL OR match_rate_1 >= 0) AND (match_rate_2 IS NULL OR match_rate_2 >= 0) "
                           "AND (match_cap_1 IS NULL OR (match_cap_1 >= 0 AND match_cap_1 <= 1)) "
                           "AND (match_cap_2 IS NULL OR (match_cap_2 >= 0 AND match_cap_2 <= 1)) "
                           "AND (deferral_1 IS NULL OR deferral_1 >= 0) AND (deferral_2 IS NULL OR deferral_2 >= 0)",
                           name=op.f("ck_tax_profiles_plan_inputs_nonneg")),
        sa.CheckConstraint("tax_year IS NULL OR (tax_year >= 2000 AND tax_year <= 2100)", name=op.f("ck_tax_profiles_tax_year_valid")),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolios.id"], name=op.f("fk_tax_profiles_portfolio_id_portfolios"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("portfolio_id", name=op.f("pk_tax_profiles")),
    )
    op.create_table(
        "resource_links",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("category", sa.String(length=16), nullable=False, server_default="other"),
        sa.Column("notes", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_resource_links_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resource_links")),
    )
    op.create_index(op.f("ix_resource_links_user_id"), "resource_links", ["user_id"], unique=False)

    # Same protection as every other table (see 0001): block Supabase's public REST API.
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE "tax_profiles" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "resource_links" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_index(op.f("ix_resource_links_user_id"), table_name="resource_links")
    op.drop_table("resource_links")
    op.drop_table("tax_profiles")
