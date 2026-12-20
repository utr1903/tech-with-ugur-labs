"""Tests for the unsupported-K record."""

from __future__ import annotations

from app.cases import CASE_NAMES, case_named
from app.checks.unsupported import unsupported_record


def test_unsupported_k_is_refused_at_its_last_column() -> None:
    # Property: for every case K 1 = 0 and factor refuses at column 3.
    for name in CASE_NAMES:
        record = unsupported_record(case_named(name))
        assert record.passed
        assert "factor refuses it, at column 3" in record.limit
        assert "refuse" not in record.computed
        assert record.meshes == "2"
