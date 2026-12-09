"""FastAPI application exposing the membership application intake endpoint."""

from __future__ import annotations

import uuid

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.crypto import configure_security
from app.db import get_session
from app.domain.company_name import CompanyNameError
from app.domain.credit_code import CreditCodeError
from app.models.application import MembershipApplication
from app.schemas import ApplicationCreate, ApplicationDetail, ApplicationRead, mask_mobile
from app.services.applications import MembershipApplicationService, SubmissionContext


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or Settings.from_env()
    configure_security(resolved.field_keys, resolved.hash_keys)

    app = FastAPI(
        title="Membership Application Intake",
        version="1.0.0",
        description="Public website membership applications for the member space platform.",
    )

    @app.exception_handler(CreditCodeError)
    async def credit_code_error(_request, exc: CreditCodeError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": "invalid_unified_credit_code",
                "reason": exc.reason,
                "detail": str(exc),
            },
        )

    @app.exception_handler(CompanyNameError)
    async def company_name_error(_request, exc: CompanyNameError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": "invalid_company_name", "detail": str(exc)},
        )

    def request_context(
        x_org_id: uuid.UUID = Header(description="Tenant organisation id"),
        x_site_id: uuid.UUID = Header(description="Website site id"),
        x_actor_id: uuid.UUID | None = Header(default=None, description="Staff operator id"),
    ) -> SubmissionContext:
        return SubmissionContext(org_id=x_org_id, site_id=x_site_id, created_by=x_actor_id)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.post(
        "/api/v1/membership/applications",
        response_model=ApplicationRead,
        status_code=201,
    )
    def submit_application(
        payload: ApplicationCreate,
        context: SubmissionContext = Depends(request_context),
        session: Session = Depends(get_session),
    ) -> ApplicationRead:
        result = MembershipApplicationService(session).submit(payload, context)
        session.commit()
        return ApplicationRead.model_validate(result.application)

    @app.get(
        "/api/v1/membership/applications/{application_no}",
        response_model=ApplicationDetail,
    )
    def read_application(
        application_no: str,
        context: SubmissionContext = Depends(request_context),
        session: Session = Depends(get_session),
    ) -> ApplicationDetail:
        row = session.scalar(
            select(MembershipApplication).where(
                MembershipApplication.application_no == application_no,
                MembershipApplication.org_id == context.org_id,
                MembershipApplication.deleted_at.is_(None),
            )
        )
        if row is None:
            raise HTTPException(status_code=404, detail="application not found")
        return ApplicationDetail(
            id=row.id,
            application_no=row.application_no,
            company_name=row.company_name,
            company_size=row.company_size,
            status=row.status,
            dedupe_key=row.dedupe_key,
            created_at=row.created_at,
            unified_credit_code=row.unified_credit_code,
            industry_code=row.industry_code,
            founded_year=row.founded_year,
            contact_name=row.contact_name,
            contact_title=row.contact_title,
            mobile_masked=mask_mobile(row.mobile),
            wechat_present=bool(row.wechat_id),
            interest_types=list(row.interest_types),
            expected_seats=row.expected_seats,
            expected_move_in_month=row.expected_move_in_month,
            referral_source=row.referral_source,
            referrer_note=row.referrer_note,
            consent_version=row.consent_version,
            utm_source=row.utm_source,
            utm_medium=row.utm_medium,
            utm_campaign=row.utm_campaign,
            lead_id=row.lead_id,
        )

    return app


app = create_app()
