"""Checks for the PASS/FAIL table of `make isolation`."""

from __future__ import annotations

import pytest

from app.verify.walls import Wall, write_walls


def test_table_prints_one_line_per_wall_and_a_summary(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: each wall is one PASS/FAIL line, then "N of M checks passed".
    failed = write_walls((Wall("a", True, "fine"), Wall("b", False, "open")))
    assert capsys.readouterr().out.splitlines() == [
        "PASS  a  fine",
        "FAIL  b  open",
        "1 of 2 checks passed",
    ]
    assert failed == 1


def test_table_of_nothing_still_prints_a_summary(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: an empty table says so rather than printing nothing.
    assert write_walls(()) == 0
    assert capsys.readouterr().out == "0 of 0 checks passed\n"
