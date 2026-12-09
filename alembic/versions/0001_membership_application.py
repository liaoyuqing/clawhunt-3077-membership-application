"""membership_application and its daily application-number counter

Revision ID: 0001
Revises:
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "membership_application_seq",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("last_seq", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("day"),
        sa.CheckConstraint("last_seq >= 1", name="ck_ma_seq_last_seq"),
    )

    op.create_table(
        "membership_application",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("application_no", sa.String(length=14), nullable=False),
        sa.Column("company_name", sa.String(length=200), nullable=False),
        sa.Column("company_name_normalized", sa.String(length=200), nullable=False),
        sa.Column("unified_credit_code", sa.String(length=18), nullable=True),
        sa.Column("industry_code", sa.String(length=32), nullable=False),
        sa.Column("company_size", sa.String(length=16), nullable=False),
        sa.Column("founded_year", sa.SmallInteger(), nullable=True),
        sa.Column("contact_name", sa.String(length=64), nullable=False),
        sa.Column("contact_title", sa.String(length=64), nullable=True),
        sa.Column("mobile", sa.Text(), nullable=False),
        sa.Column("mobile_hash", sa.String(length=80), nullable=False),
        sa.Column("wechat_id", sa.Text(), nullable=True),
        sa.Column("interest_types", postgresql.ARRAY(sa.String(length=32)), nullable=False),
        sa.Column("expected_seats", sa.SmallInteger(), nullable=True),
        sa.Column("expected_move_in_month", sa.String(length=7), nullable=True),
        sa.Column("referral_source", sa.String(length=16), nullable=False),
        sa.Column("referrer_note", sa.String(length=200), nullable=True),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("attachment_media_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("consent_version", sa.String(length=16), nullable=False),
        sa.Column("utm_source", sa.String(length=100), nullable=True),
        sa.Column("utm_medium", sa.String(length=100), nullable=True),
        sa.Column("utm_campaign", sa.String(length=100), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default=sa.text("'submitted'")),
        sa.Column("lead_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("dedupe_key", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(r"application_no ~ '^MA[0-9]{12}$'", name="ck_ma_application_no_format"),
        sa.CheckConstraint("char_length(company_name) BETWEEN 1 AND 200", name="ck_ma_company_name_length"),
        sa.CheckConstraint(
            r"unified_credit_code IS NULL OR unified_credit_code ~ '^[0-9A-HJ-NPQRTUWXY]{18}$'",
            name="ck_ma_credit_code_format",
        ),
        sa.CheckConstraint(
            "company_size IN ('1-10', '11-50', '51-200', '201-500', '500_plus')",
            name="ck_ma_company_size",
        ),
        sa.CheckConstraint("founded_year IS NULL OR founded_year BETWEEN 1900 AND 2100", name="ck_ma_founded_year"),
        sa.CheckConstraint(
            "cardinality(interest_types) BETWEEN 1 AND 5 AND "
            "interest_types <@ ARRAY['office_space', 'resource_matching', 'events', 'academy', 'services']::varchar[]",
            name="ck_ma_interest_types",
        ),
        sa.CheckConstraint(
            "expected_seats IS NULL OR expected_seats BETWEEN 1 AND 9999", name="ck_ma_expected_seats"
        ),
        sa.CheckConstraint(
            r"expected_move_in_month IS NULL OR expected_move_in_month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'",
            name="ck_ma_move_in_month",
        ),
        sa.CheckConstraint(
            "referral_source IN ('search', 'friend', 'event', 'media', 'other')",
            name="ck_ma_referral_source",
        ),
        sa.CheckConstraint("char_length(description) BETWEEN 1 AND 500", name="ck_ma_description_length"),
        sa.CheckConstraint(
            "status IN ('submitted', 'synced_to_lead', 'sync_failed', 'duplicate', 'withdrawn')",
            name="ck_ma_status",
        ),
        sa.CheckConstraint(r"dedupe_key ~ '^[0-9a-f]{64}$'", name="ck_ma_dedupe_key_format"),
        sa.CheckConstraint(r"mobile_hash ~ '^v1:[0-9a-f]{64}$'", name="ck_ma_mobile_hash_format"),
    )

    op.create_index("uq_ma_application_no", "membership_application", ["application_no"], unique=True)
    op.create_index("ix_ma_mobile_hash", "membership_application", ["mobile_hash"])
    op.create_index("ix_ma_dedupe_key", "membership_application", ["dedupe_key"])
    op.create_index("ix_ma_company_name_normalized", "membership_application", ["company_name_normalized"])
    op.create_index("ix_ma_org_status", "membership_application", ["org_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_ma_org_status", table_name="membership_application")
    op.drop_index("ix_ma_company_name_normalized", table_name="membership_application")
    op.drop_index("ix_ma_dedupe_key", table_name="membership_application")
    op.drop_index("ix_ma_mobile_hash", table_name="membership_application")
    op.drop_index("uq_ma_application_no", table_name="membership_application")
    op.drop_table("membership_application")
    op.drop_table("membership_application_seq")
