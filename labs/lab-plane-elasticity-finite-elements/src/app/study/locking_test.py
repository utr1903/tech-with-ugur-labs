"""Tests for the locking study."""

from __future__ import annotations

from app.logging_setup import Logger
from app.study.locking import locking_row


def test_locking_rows_match_formula(log: Logger) -> None:
    # Property: nx in (1, 2, 5, 10): Q4 zeta equals (55) to 1e-10; T3 is stiffer
    # than the prediction's Q4 value or at least below 1.
    for nx in (1, 2, 5, 10):
        row = locking_row(nx, log=log)
        assert abs(row.q4 - row.predicted) <= 1e-10
        assert row.ratio == (1.0 / nx) / 0.1
        assert 0.0 < row.t3 < 1.0
