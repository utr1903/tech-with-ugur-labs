"""Checks for the PASS/FAIL tables of `make verify` and `make isolation`."""

from __future__ import annotations

import pytest

from app.verify.checks import Check
from app.verify.report import write_table, write_verdicts


def test_table_prints_one_line_per_check_and_a_summary(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: each check is one PASS/FAIL line, then "N of M checks passed".
    failed = write_table((Check("a", True, "fine"), Check("b", False, "broken")))
    assert capsys.readouterr().out.splitlines() == [
        "PASS  a  fine",
        "FAIL  b  broken",
        "1 of 2 checks passed",
    ]
    assert failed == 1


def test_table_of_nothing_still_prints_a_summary(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: an empty table says so rather than printing nothing.
    assert write_table(()) == 0
    assert capsys.readouterr().out == "0 of 0 checks passed\n"


def test_verdicts_align_group_check_result_and_detail(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: one aligned row per check under a header, then the total.
    checks = (
        Check("lcg wire", True, "fine", group="works"),
        Check("key", False, "differs", group="breaks"),
    )
    assert write_verdicts(checks) == 1
    assert capsys.readouterr().out.splitlines() == [
        "group   check     result  detail",
        "works   lcg wire  PASS    fine",
        "breaks  key       FAIL    differs",
        "1 of 2 checks passed",
    ]
