"""Tests for the locking check."""

from __future__ import annotations

from dataclasses import replace

from app.checks.locking import check_locking
from app.logging_setup import Logger
from app.study.locking import locking_table, predicted_ratio


def test_locking_check_holds_for_q4_and_prints_t3(log: Logger) -> None:
    # Property: one Q4 line per row at rounding, one T3 line per row, no limit.
    results = check_locking(locking_table(log=log))
    assert len(results) == 14
    assert all(r.passed for r in results)
    assert {r.limit for r in results if r.element == "t3"} == {"no closed form"}
    assert [r.held_to_limit for r in results] == [True] * 7 + [False] * 7


def test_locking_check_catches_wrong_prediction(log: Logger) -> None:
    # Property: a prediction made with nu = 0.25 fails every Q4 line.
    rows = tuple(
        replace(row, predicted=predicted_ratio(row.ratio, 0.25))
        for row in locking_table(log=log)
    )
    q4 = [r for r in check_locking(rows) if r.element == "q4"]
    assert not any(r.passed for r in q4)
