"""Per-day counter used to allocate application numbers."""

from __future__ import annotations

from datetime import date

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class MembershipApplicationSeq(Base):
    """Infrastructure table: one row per business day.

    The counter is incremented with an atomic UPSERT, so two concurrent intake
    requests can never receive the same sequence number.
    """

    __tablename__ = "membership_application_seq"

    day: Mapped[date] = mapped_column(sa.Date, primary_key=True)
    last_seq: Mapped[int] = mapped_column(sa.Integer, nullable=False)

    __table_args__ = (sa.CheckConstraint("last_seq >= 1", name="ck_ma_seq_last_seq"),)
