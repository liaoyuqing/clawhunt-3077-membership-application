"""Shared constants and factories for the test suite."""

from __future__ import annotations

import uuid

from app.schemas import ApplicationCreate
from app.services.applications import SubmissionContext

ORG_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")
SITE_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
ACTOR_ID = uuid.UUID("33333333-3333-4333-8333-333333333333")

TENANT_HEADERS = {
    "X-Org-Id": str(ORG_ID),
    "X-Site-Id": str(SITE_ID),
    "X-Actor-Id": str(ACTOR_ID),
}

CONTEXT = SubmissionContext(org_id=ORG_ID, site_id=SITE_ID, created_by=ACTOR_ID)

VALID_CREDIT_CODES = (
    "91330106MA2B3C4D5D",
    "91310115MA1K7H9P25",
    "91440300MA5F2N8Q7H",
)

INVALID_CREDIT_CODES = (
    ("91330106MA2B3C4D5E", "checksum"),
    ("91310115MA1K7H9P2I", "charset"),
    ("91440300MA5F2N8Q7", "length"),
)

COMPANY_NAME_VARIANTS = (
    "  星桥（杭州）科技有限公司  ",
    "星桥(杭州)科技有限公司",
    "星桥 （杭州） 科技有限公司",
    "星桥\u3000(杭州)\u3000科技有限公司",
)


def payload_dict(**overrides) -> dict:
    data: dict = {
        "company_name": "星桥（杭州）科技有限公司",
        "unified_credit_code": None,
        "industry_code": "IND-SOFTWARE",
        "company_size": "51-200",
        "founded_year": 2016,
        "contact_name": "林茂",
        "contact_title": "运营负责人",
        "mobile": "13800138000",
        "wechat_id": "xingqiao_demo",
        "interest_types": ["office_space", "resource_matching"],
        "expected_seats": 12,
        "expected_move_in_month": "2027-03",
        "referral_source": "search",
        "referrer_note": None,
        "description": "希望了解会员空间的工位与服务。",
        "attachment_media_id": None,
        "consent_version": "2026-11",
        "utm_source": "website",
        "utm_medium": "organic",
        "utm_campaign": "winter",
    }
    data.update(overrides)
    return data


def make_payload(**overrides) -> ApplicationCreate:
    return ApplicationCreate(**payload_dict(**overrides))
