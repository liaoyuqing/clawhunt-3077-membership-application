"""Intake service: validate, classify duplicates and persist one application."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.company_name import normalize_company_name
from app.domain.credit_code import validate_credit_code
from app.domain.dedupe import build_dedupe_identity
from app.domain.enums import ApplicationStatus
from app.models.application import MembershipApplication
from app.schemas import ApplicationCreate
from app.services.application_no import reserve_application_no


@dataclass(frozen=True)
class SubmissionContext:
    org_id: uuid.UUID
    site_id: uuid.UUID
    created_by: uuid.UUID | None = None


@dataclass(frozen=True)
class SubmissionResult:
    application: MembershipApplication
    duplicate_of_id: uuid.UUID | None


class MembershipApplicationService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def submit(self, payload: ApplicationCreate, context: SubmissionContext) -> SubmissionResult:
        credit_code = validate_credit_code(payload.unified_credit_code)
        normalized_name = normalize_company_name(payload.company_name)
        identity = build_dedupe_identity(
            mobile=payload.mobile,
            company_name=payload.company_name,
            unified_credit_code=credit_code,
        )
        duplicate_of_id = self._active_duplicate(identity.dedupe_key)
        application = MembershipApplication(
            application_no=reserve_application_no(self._session),
            company_name=payload.company_name,
            company_name_normalized=normalized_name,
            unified_credit_code=credit_code,
            industry_code=payload.industry_code,
            company_size=payload.company_size,
            founded_year=payload.founded_year,
            contact_name=payload.contact_name,
            contact_title=payload.contact_title,
            mobile=payload.mobile,
            mobile_hash=identity.mobile_hash,
            wechat_id=payload.wechat_id,
            interest_types=[item.value for item in payload.interest_types],
            expected_seats=payload.expected_seats,
            expected_move_in_month=payload.expected_move_in_month,
            referral_source=payload.referral_source,
            referrer_note=payload.referrer_note,
            description=payload.description,
            attachment_media_id=payload.attachment_media_id,
            consent_version=payload.consent_version,
            utm_source=payload.utm_source,
            utm_medium=payload.utm_medium,
            utm_campaign=payload.utm_campaign,
            status=(
                ApplicationStatus.DUPLICATE if duplicate_of_id else ApplicationStatus.SUBMITTED
            ),
            lead_id=None,
            dedupe_key=identity.dedupe_key,
            org_id=context.org_id,
            site_id=context.site_id,
            created_by=context.created_by,
        )
        self._session.add(application)
        self._session.flush()
        return SubmissionResult(application=application, duplicate_of_id=duplicate_of_id)

    def _active_duplicate(self, dedupe_key: str) -> uuid.UUID | None:
        stmt = (
            select(MembershipApplication.id)
            .where(
                MembershipApplication.dedupe_key == dedupe_key,
                MembershipApplication.status != ApplicationStatus.WITHDRAWN,
                MembershipApplication.deleted_at.is_(None),
            )
            .order_by(MembershipApplication.created_at)
            .limit(1)
        )
        return self._session.execute(stmt).scalar_one_or_none()
