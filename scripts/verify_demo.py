"""端到端演示：迁移 -> 两次提交 -> 重复判定 -> 原始列密文检查。

用法：
  export MEMBERSHIP_DATABASE_URL='postgresql+psycopg://...'
  python scripts/verify_demo.py

脚本使用独立的 schema（默认 clawhunt_3077_demo），运行结束后删除，不触碰业务库。
手机号、企业名均为虚构数据。
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

DEMO_SCHEMA = os.environ.get("MEMBERSHIP_DEMO_SCHEMA", "clawhunt_3077_demo")
DATABASE_URL = os.environ.get("MEMBERSHIP_DATABASE_URL", "").strip()
if not DATABASE_URL:
    raise SystemExit("MEMBERSHIP_DATABASE_URL is required")

os.environ["MEMBERSHIP_DB_SCHEMA"] = DEMO_SCHEMA
if not os.environ.get("MEMBERSHIP_FIELD_KEY"):
    from cryptography.fernet import Fernet

    os.environ["MEMBERSHIP_FIELD_KEY"] = Fernet.generate_key().decode("ascii")
if not os.environ.get("MEMBERSHIP_HASH_KEY"):
    os.environ["MEMBERSHIP_HASH_KEY"] = uuid.uuid4().hex + uuid.uuid4().hex

import logging  # noqa: E402

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, select, text  # noqa: E402

from app.crypto import configure_security  # noqa: E402
from app.models.application import MembershipApplication  # noqa: E402
from app.schemas import ApplicationCreate, mask_mobile  # noqa: E402
from app.services.applications import (  # noqa: E402
    MembershipApplicationService,
    SubmissionContext,
)

ORG_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")
SITE_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
CONTEXT = SubmissionContext(org_id=ORG_ID, site_id=SITE_ID, created_by=None)

PAYLOAD = dict(
    industry_code="IND-SOFTWARE",
    company_size="51-200",
    founded_year=2016,
    contact_name="林茂",
    contact_title="运营负责人",
    mobile="13800138000",
    wechat_id="demo_contact",
    interest_types=["office_space", "resource_matching"],
    expected_seats=12,
    expected_move_in_month="2027-03",
    referral_source="search",
    referrer_note=None,
    description="希望了解会员空间的工位与服务。",
    attachment_media_id=None,
    consent_version="2026-11",
    utm_source="website",
    utm_medium="organic",
    utm_campaign="winter",
)


configure_security(
    os.environ["MEMBERSHIP_FIELD_KEY"], os.environ["MEMBERSHIP_HASH_KEY"]
)
logging.getLogger("alembic").setLevel(logging.WARNING)


def migrate() -> None:
    config = Config(str(REPO_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")


def main() -> int:
    admin = create_engine(DATABASE_URL, future=True)
    with admin.begin() as connection:
        connection.execute(text(f'DROP SCHEMA IF EXISTS "{DEMO_SCHEMA}" CASCADE'))
        connection.execute(text(f'CREATE SCHEMA "{DEMO_SCHEMA}"'))
    admin.dispose()

    from app.db import get_engine, get_sessionmaker

    engine = get_engine()
    factory = get_sessionmaker()
    failures = 0
    try:
        migrate()
        print(f"schema={DEMO_SCHEMA} migrated=ok")

        service_input = ApplicationCreate(company_name="星桥（杭州）科技有限公司", **PAYLOAD)
        variant_input = ApplicationCreate(company_name=" 星桥 (杭州) 科技有限公司 ", **PAYLOAD)
        other_input = ApplicationCreate(
            company_name="云帆（杭州）科技有限公司",
            **{**PAYLOAD, "mobile": "13900139000"},
        )

        with factory() as session:
            first = MembershipApplicationService(session).submit(service_input, CONTEXT)
            second = MembershipApplicationService(session).submit(variant_input, CONTEXT)
            third = MembershipApplicationService(session).submit(other_input, CONTEXT)
            session.commit()

            print(f"first   no={first.application.application_no} status={first.application.status.value}")
            print(f"second  no={second.application.application_no} status={second.application.status.value}")
            print(f"third   no={third.application.application_no} status={third.application.status.value}")
            failures += 0 if second.application.status.value == "duplicate" else 1
            failures += 0 if first.application.dedupe_key == second.application.dedupe_key else 1
            failures += 0 if first.application.dedupe_key != third.application.dedupe_key else 1

            raw = session.execute(
                text("SELECT mobile, wechat_id FROM membership_application ORDER BY created_at")
            ).all()
            token = raw[0].mobile
            plain_mobile = session.execute(
                select(MembershipApplication.mobile).order_by(MembershipApplication.created_at)
            ).scalars().first()
            plain_wechat = session.execute(
                select(MembershipApplication.wechat_id)
                .where(MembershipApplication.wechat_id.is_not(None))
                .order_by(MembershipApplication.created_at)
            ).scalars().first()
            print(f"raw_mobile_prefix={token[:6]} raw_mobile_len={len(token)}")
            print(f"plaintext_visible_in_column={'13800138000' in token}")
            print(f"decrypted_mobile={plain_mobile}")
            print(f"decrypted_wechat={plain_wechat}")
            print(f"masked_mobile={mask_mobile(plain_mobile)}")
            failures += 0 if "13800138000" not in token else 1
            failures += 0 if token.startswith("gAAAAA") else 1

            session.execute(
                text(
                    "UPDATE membership_application "
                    "SET mobile = wechat_id, wechat_id = mobile "
                    "WHERE wechat_id IS NOT NULL"
                )
            )
            session.expire_all()
            swapped_rejected = False
            try:
                session.execute(select(MembershipApplication.mobile)).scalars().all()
            except ValueError:
                swapped_rejected = True
            print(f"swapped_token_rejected={swapped_rejected}")
            failures += 0 if swapped_rejected else 1
            session.rollback()

        print(f"failures={failures}")
        return 1 if failures else 0
    finally:
        engine.dispose()
        admin = create_engine(DATABASE_URL, future=True)
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{DEMO_SCHEMA}" CASCADE'))
        admin.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
