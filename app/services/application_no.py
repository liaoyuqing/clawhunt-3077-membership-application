"""Application number allocation: MA + YYYYMMDD + a 4-digit daily sequence."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.models.application import MembershipApplication

# The customers are in mainland China; the fixed UTC+8 offset has no DST.
BUSINESS_TIMEZONE = timezone(timedelta(hours=8))
MAX_DAILY_SEQUENCE = 9999

_RESERVE_SQL = sa.text(
    """
    INSERT INTO membership_application_seq (day, last_seq)
    VALUES (:day, 1)
    ON CONFLICT (day) DO UPDATE
        SET last_seq = membership_application_seq.last_seq + 1
    RETURNING last_seq
    """
)


class ApplicationNumberExhausted(RuntimeError):
    """More than 9999 applications were created on one business day."""


def business_day(moment: datetime | None = None) -> datetime.date:
    current = moment or datetime.now(tz=BUSINESS_TIMEZONE)
    if current.tzinfo is None:
        current = current.replace(tzinfo=BUSINESS_TIMEZONE)
    return current.astimezone(BUSINESS_TIMEZONE).date()


def reserve_application_no(session: Session, moment: datetime | None = None) -> str:
    day = business_day(moment)
    sequence = session.execute(_RESERVE_SQL, {"day": day}).scalar_one()
    if sequence > MAX_DAILY_SEQUENCE:
        raise ApplicationNumberExhausted(f"daily sequence exhausted on {day.isoformat()}")
    return f"MA{day:%Y%m%d}{sequence:04d}"
