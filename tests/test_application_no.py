"""Application number format, daily sequence and concurrency safety."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.services.application_no import (
    ApplicationNumberExhausted,
    business_day,
    reserve_application_no,
)
from app.services.applications import MembershipApplicationService
from tests.helpers import CONTEXT, make_payload

NUMBER = re.compile(r"^MA([0-9]{8})([0-9]{4})$")


def _submit(session, **overrides):
    result = MembershipApplicationService(session).submit(make_payload(**overrides), CONTEXT)
    session.commit()
    return result.application.application_no


def test_format_is_ma_plus_date_plus_four_digits(session) -> None:
    number = _submit(session)
    match = NUMBER.match(number)
    assert match, number
    assert match.group(1) == f"{business_day():%Y%m%d}"


def test_the_daily_sequence_increments(session) -> None:
    first = _submit(session)
    second = _submit(session, mobile="13900139000")
    assert first.endswith("0001")
    assert second.endswith("0002")


def test_concurrent_submissions_never_share_a_number(engine) -> None:
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def worker(index: int) -> str:
        with factory() as worker_session:
            result = MembershipApplicationService(worker_session).submit(
                make_payload(mobile=f"138001380{index:02d}", company_name=f"并发样例{index}有限公司"),
                CONTEXT,
            )
            number = result.application.application_no
            worker_session.commit()
            return number

    with ThreadPoolExecutor(max_workers=8) as pool:
        numbers = list(pool.map(worker, range(8)))

    assert len(set(numbers)) == 8
    assert {number[-4:] for number in numbers} == {f"{value:04d}" for value in range(1, 9)}


def test_9999_is_the_last_number_of_a_day(session) -> None:
    day = business_day()
    session.execute(
        text("INSERT INTO membership_application_seq (day, last_seq) VALUES (:day, 9998)"),
        {"day": day},
    )
    assert reserve_application_no(session) == f"MA{day:%Y%m%d}9999"
    session.rollback()


def test_the_day_is_exhausted_after_9999(session) -> None:
    day = business_day()
    session.execute(
        text("INSERT INTO membership_application_seq (day, last_seq) VALUES (:day, 9999)"),
        {"day": day},
    )
    with pytest.raises(ApplicationNumberExhausted):
        reserve_application_no(session)
    session.rollback()
