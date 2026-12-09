"""HTTP contract of the intake endpoint."""

from __future__ import annotations

import re
import uuid

from tests.helpers import (
    COMPANY_NAME_VARIANTS,
    INVALID_CREDIT_CODES,
    TENANT_HEADERS,
    VALID_CREDIT_CODES,
    payload_dict,
)

NUMBER = re.compile(r"^MA[0-9]{12}$")


def _post(client, **overrides):
    return client.post(
        "/api/v1/membership/applications",
        json=payload_dict(**overrides),
        headers=TENANT_HEADERS,
    )


def test_healthz(client) -> None:
    assert client.get("/healthz").json() == {"status": "ok"}


def test_create_returns_201_and_a_number(client) -> None:
    response = _post(client)
    assert response.status_code == 201, response.text
    body = response.json()
    assert NUMBER.match(body["application_no"])
    assert body["status"] == "submitted"
    assert body["company_size"] == "51-200"
    assert "mobile" not in body
    assert "wechat_id" not in body


def test_detail_masks_the_mobile(client) -> None:
    created = _post(client).json()
    response = client.get(
        f"/api/v1/membership/applications/{created['application_no']}", headers=TENANT_HEADERS
    )
    assert response.status_code == 200
    body = response.json()
    assert body["mobile_masked"] == "138****8000"
    assert body["wechat_present"] is True
    assert "13800138000" not in response.text
    assert "xingqiao_demo" not in response.text


def test_credit_code_checksum_error_returns_422(client) -> None:
    response = _post(client, unified_credit_code=INVALID_CREDIT_CODES[0][0])
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "invalid_unified_credit_code"
    assert body["reason"] == "checksum"


def test_credit_code_is_normalised_before_storage(client) -> None:
    response = _post(client, unified_credit_code=" 91330106ma2b3c4d5d ")
    assert response.status_code == 201, response.text
    created = response.json()
    detail = client.get(
        f"/api/v1/membership/applications/{created['application_no']}", headers=TENANT_HEADERS
    ).json()
    assert detail["unified_credit_code"] == VALID_CREDIT_CODES[0]


def test_company_name_spelling_variants_are_duplicates(client) -> None:
    first = _post(client, company_name=COMPANY_NAME_VARIANTS[0]).json()
    second = _post(client, company_name=COMPANY_NAME_VARIANTS[1]).json()
    assert first["status"] == "submitted"
    assert second["status"] == "duplicate"
    assert first["dedupe_key"] == second["dedupe_key"]


def test_wechat_is_optional(client) -> None:
    created = _post(client, wechat_id=None).json()
    detail = client.get(
        f"/api/v1/membership/applications/{created['application_no']}", headers=TENANT_HEADERS
    ).json()
    assert detail["wechat_present"] is False


def test_description_over_500_characters_is_rejected(client) -> None:
    response = _post(client, description="桥" * 501)
    assert response.status_code == 422
    assert any("description" in item["loc"] for item in response.json()["detail"])


def test_unknown_referral_source_is_rejected(client) -> None:
    response = _post(client, referral_source="billboard")
    assert response.status_code == 422


def test_repeated_interest_is_rejected(client) -> None:
    response = _post(client, interest_types=["events", "events"])
    assert response.status_code == 422


def test_missing_tenant_header_is_rejected(client) -> None:
    response = client.post(
        "/api/v1/membership/applications",
        json=payload_dict(),
    )
    assert response.status_code == 422


def test_unknown_application_is_404(client) -> None:
    response = client.get("/api/v1/membership/applications/MA202601010001", headers=TENANT_HEADERS)
    assert response.status_code == 404


def test_another_org_cannot_read_the_application(client) -> None:
    created = _post(client).json()
    other = dict(TENANT_HEADERS, **{"X-Org-Id": str(uuid.uuid4())})
    response = client.get(
        f"/api/v1/membership/applications/{created['application_no']}", headers=other
    )
    assert response.status_code == 404
