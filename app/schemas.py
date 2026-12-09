"""Request and response models for the intake endpoint."""

from __future__ import annotations

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.crypto import normalize_mobile
from app.domain.enums import ApplicationStatus, CompanySize, InterestType, ReferralSource

MONTH_PATTERN = re.compile(r"^[0-9]{4}-(0[1-9]|1[0-2])$")


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    company_name: str = Field(min_length=2, max_length=200)
    unified_credit_code: str | None = Field(default=None, max_length=32)
    industry_code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{1,31}$")
    company_size: CompanySize
    founded_year: int | None = Field(default=None, ge=1900, le=2100)
    contact_name: str = Field(min_length=1, max_length=64)
    contact_title: str | None = Field(default=None, max_length=64)
    mobile: str = Field(min_length=6, max_length=32)
    wechat_id: str | None = Field(default=None, max_length=64)
    interest_types: list[InterestType] = Field(min_length=1, max_length=5)
    expected_seats: int | None = Field(default=None, ge=1, le=9999)
    expected_move_in_month: str | None = None
    referral_source: ReferralSource
    referrer_note: str | None = Field(default=None, max_length=200)
    description: str = Field(min_length=1, max_length=500)
    attachment_media_id: uuid.UUID | None = None
    consent_version: str = Field(min_length=1, max_length=16)
    utm_source: str | None = Field(default=None, max_length=100)
    utm_medium: str | None = Field(default=None, max_length=100)
    utm_campaign: str | None = Field(default=None, max_length=100)

    @field_validator("mobile")
    @classmethod
    def _check_mobile(cls, value: str) -> str:
        return normalize_mobile(value)

    @field_validator("unified_credit_code")
    @classmethod
    def _blank_code_is_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None

    @field_validator("interest_types")
    @classmethod
    def _interest_unique(cls, value: list[InterestType]) -> list[InterestType]:
        if len({item.value for item in value}) != len(value):
            raise ValueError("interest_types must not repeat a value")
        return value

    @field_validator("expected_move_in_month")
    @classmethod
    def _month_format(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not MONTH_PATTERN.match(value):
            raise ValueError("expected_move_in_month must be YYYY-MM")
        return value


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    application_no: str
    company_name: str
    company_size: CompanySize
    status: ApplicationStatus
    dedupe_key: str
    created_at: datetime


class ApplicationDetail(ApplicationRead):
    unified_credit_code: str | None
    industry_code: str
    founded_year: int | None
    contact_name: str
    contact_title: str | None
    mobile_masked: str
    wechat_present: bool
    interest_types: list[str]
    expected_seats: int | None
    expected_move_in_month: str | None
    referral_source: ReferralSource
    referrer_note: str | None
    consent_version: str
    utm_source: str | None
    utm_medium: str | None
    utm_campaign: str | None
    lead_id: uuid.UUID | None


def mask_mobile(mobile: str) -> str:
    digits = normalize_mobile(mobile)
    return digits[:3] + "****" + digits[-4:]
