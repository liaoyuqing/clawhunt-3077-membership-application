"""membership_application: one row per website membership application."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums import ApplicationStatus, CompanySize, InterestType, ReferralSource, enum_column
from app.models.base import Base, UnifiedBusinessColumns
from app.models.types import EncryptedText

_COMPANY_SIZES = ", ".join(f"'{m.value}'" for m in CompanySize)
_BUSINESS_INTERESTS = ", ".join(f"'{m.value}'" for m in InterestType)
_REFERRAL_SOURCES = ", ".join(f"'{m.value}'" for m in ReferralSource)
_STATUSES = ", ".join(f"'{m.value}'" for m in ApplicationStatus)


class MembershipApplication(UnifiedBusinessColumns, Base):
    __tablename__ = "membership_application"

    application_no: Mapped[str] = mapped_column(sa.String(14), nullable=False)
    company_name: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    company_name_normalized: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    unified_credit_code: Mapped[str | None] = mapped_column(sa.String(18), nullable=True)
    industry_code: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    company_size: Mapped[CompanySize] = mapped_column(enum_column(CompanySize, 16), nullable=False)
    founded_year: Mapped[int | None] = mapped_column(sa.SmallInteger, nullable=True)
    contact_name: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    contact_title: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    mobile: Mapped[str] = mapped_column(EncryptedText("mobile"), nullable=False)
    mobile_hash: Mapped[str] = mapped_column(sa.String(80), nullable=False)
    wechat_id: Mapped[str | None] = mapped_column(EncryptedText("wechat_id"), nullable=True)
    interest_types: Mapped[list[str]] = mapped_column(ARRAY(sa.String(32)), nullable=False)
    expected_seats: Mapped[int | None] = mapped_column(sa.SmallInteger, nullable=True)
    expected_move_in_month: Mapped[str | None] = mapped_column(sa.String(7), nullable=True)
    referral_source: Mapped[ReferralSource] = mapped_column(enum_column(ReferralSource, 16), nullable=False)
    referrer_note: Mapped[str | None] = mapped_column(sa.String(200), nullable=True)
    description: Mapped[str] = mapped_column(sa.String(500), nullable=False)
    attachment_media_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    consent_version: Mapped[str] = mapped_column(sa.String(16), nullable=False)
    utm_source: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
    utm_medium: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
    utm_campaign: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
    status: Mapped[ApplicationStatus] = mapped_column(
        enum_column(ApplicationStatus, 16), nullable=False, default=ApplicationStatus.SUBMITTED
    )
    lead_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    dedupe_key: Mapped[str] = mapped_column(sa.String(64), nullable=False)

    __table_args__ = (
        sa.CheckConstraint(r"application_no ~ '^MA[0-9]{12}$'", name="ck_ma_application_no_format"),
        sa.CheckConstraint(
            "char_length(company_name) BETWEEN 1 AND 200", name="ck_ma_company_name_length"
        ),
        sa.CheckConstraint(
            r"unified_credit_code IS NULL OR unified_credit_code ~ '^[0-9A-HJ-NPQRTUWXY]{18}$'",
            name="ck_ma_credit_code_format",
        ),
        sa.CheckConstraint(f"company_size IN ({_COMPANY_SIZES})", name="ck_ma_company_size"),
        sa.CheckConstraint(
            "founded_year IS NULL OR founded_year BETWEEN 1900 AND 2100", name="ck_ma_founded_year"
        ),
        sa.CheckConstraint(
            f"cardinality(interest_types) BETWEEN 1 AND 5 AND interest_types <@ ARRAY[{_BUSINESS_INTERESTS}]::varchar[]",
            name="ck_ma_interest_types",
        ),
        sa.CheckConstraint(
            "expected_seats IS NULL OR expected_seats BETWEEN 1 AND 9999", name="ck_ma_expected_seats"
        ),
        sa.CheckConstraint(
            r"expected_move_in_month IS NULL OR expected_move_in_month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'",
            name="ck_ma_move_in_month",
        ),
        sa.CheckConstraint(f"referral_source IN ({_REFERRAL_SOURCES})", name="ck_ma_referral_source"),
        sa.CheckConstraint(
            "char_length(description) BETWEEN 1 AND 500", name="ck_ma_description_length"
        ),
        sa.CheckConstraint(f"status IN ({_STATUSES})", name="ck_ma_status"),
        sa.CheckConstraint(r"dedupe_key ~ '^[0-9a-f]{64}$'", name="ck_ma_dedupe_key_format"),
        sa.CheckConstraint(r"mobile_hash ~ '^v1:[0-9a-f]{64}$'", name="ck_ma_mobile_hash_format"),
        sa.Index("uq_ma_application_no", "application_no", unique=True),
        sa.Index("ix_ma_mobile_hash", "mobile_hash"),
        sa.Index("ix_ma_dedupe_key", "dedupe_key"),
        sa.Index("ix_ma_company_name_normalized", "company_name_normalized"),
        sa.Index("ix_ma_org_status", "org_id", "status"),
    )
