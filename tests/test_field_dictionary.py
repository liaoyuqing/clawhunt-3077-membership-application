"""Every persisted column must appear in the field dictionary."""

from __future__ import annotations

from pathlib import Path

from app.models.application import MembershipApplication
from app.models.sequence import MembershipApplicationSeq

DOC = Path(__file__).resolve().parents[1] / "docs" / "field-dictionary.md"


def test_every_model_column_is_documented() -> None:
    content = DOC.read_text(encoding="utf-8")
    missing = [
        column.name
        for column in MembershipApplication.__table__.columns
        if f"`{column.name}`" not in content
    ]
    assert missing == []


def test_every_counter_column_is_documented() -> None:
    content = DOC.read_text(encoding="utf-8")
    missing = [
        column.name
        for column in MembershipApplicationSeq.__table__.columns
        if f"`{column.name}`" not in content
    ]
    assert missing == []
