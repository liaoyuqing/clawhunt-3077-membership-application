"""The migrated schema and the SQLAlchemy model must stay in step."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, inspect
from sqlalchemy.exc import DataError

from app.domain.enums import ApplicationStatus, CompanySize, ReferralSource
from app.models.application import MembershipApplication
from app.models.sequence import MembershipApplicationSeq
from app.crypto import hash_mobile
from tests.helpers import ORG_ID, SITE_ID, ACTOR_ID

EXPECTED_INDEXES = {
    "uq_ma_application_no",
    "ix_ma_mobile_hash",
    "ix_ma_dedupe_key",
    "ix_ma_company_name_normalized",
    "ix_ma_org_status",
}


def test_columns_match_the_model(engine) -> None:
    inspector = inspect(engine)
    reflected = {column["name"]: column for column in inspector.get_columns("membership_application")}
    model_columns = {column.name: column for column in MembershipApplication.__table__.columns}

    assert set(reflected) == set(model_columns)
    for name, column in model_columns.items():
        assert reflected[name]["nullable"] == column.nullable, name

    assert reflected["application_no"]["type"].length == 14
    assert reflected["company_name"]["type"].length == 200
    assert reflected["unified_credit_code"]["type"].length == 18
    assert reflected["description"]["type"].length == 500
    assert reflected["dedupe_key"]["type"].length == 64


def test_check_constraints_and_indexes_exist(engine) -> None:
    inspector = inspect(engine)
    checks = {
        constraint["name"]
        for constraint in inspector.get_check_constraints("membership_application")
    }
    expected = {
        constraint.name
        for constraint in MembershipApplication.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    }
    assert expected <= checks

    indexes = {index["name"] for index in inspector.get_indexes("membership_application")}
    assert EXPECTED_INDEXES <= indexes


def test_counter_table_has_its_guard(engine) -> None:
    inspector = inspect(engine)
    checks = {
        constraint["name"]
        for constraint in inspector.get_check_constraints("membership_application_seq")
    }
    assert "ck_ma_seq_last_seq" in checks
    assert MembershipApplicationSeq.__table__.name == "membership_application_seq"


def _row(**overrides) -> MembershipApplication:
    values = dict(
        org_id=ORG_ID,
        site_id=SITE_ID,
        created_by=ACTOR_ID,
        application_no="MA202612310001",
        company_name="星桥（杭州）科技有限公司",
        company_name_normalized="星桥(杭州)科技有限公司",
        unified_credit_code=None,
        industry_code="IND-SOFTWARE",
        company_size=CompanySize.SIZE_51_200,
        founded_year=2016,
        contact_name="林茂",
        contact_title="运营负责人",
        mobile="13800138000",
        mobile_hash=hash_mobile("13800138000"),
        wechat_id=None,
        interest_types=["office_space"],
        expected_seats=12,
        expected_move_in_month="2027-03",
        referral_source=ReferralSource.SEARCH,
        referrer_note=None,
        description="希望了解会员空间的工位与服务。",
        attachment_media_id=None,
        consent_version="2026-11",
        utm_source=None,
        utm_medium=None,
        utm_campaign=None,
        status=ApplicationStatus.SUBMITTED,
        lead_id=None,
        dedupe_key="0" * 64,
    )
    values.update(overrides)
    return MembershipApplication(**values)


def test_description_over_500_is_rejected_by_the_database(session) -> None:
    session.add(_row(description="桥" * 501))
    try:
        session.flush()
    except DataError:
        session.rollback()
    else:  # pragma: no cover - only reached when the constraint is missing
        raise AssertionError("the database accepted a 501-character description")


def test_soft_delete_column_is_available_and_nullable(engine) -> None:
    inspector = inspect(engine)
    columns = {column["name"]: column for column in inspector.get_columns("membership_application")}
    assert columns["deleted_at"]["nullable"] is True
    assert columns["updated_at"]["nullable"] is False
