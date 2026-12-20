"""Checks for the table of numbered equations."""

from __future__ import annotations

from app.equations import EQUATIONS


def test_the_numbers_are_fourteen_to_thirty_two() -> None:
    # Property: the keys are exactly 14 to 32, the numbers this lab owns.
    assert set(EQUATIONS) == set(range(14, 33))


def test_every_equation_has_text() -> None:
    # Property: every entry is a non-empty single line of plain text.
    assert all(text and "\n" not in text for text in EQUATIONS.values())
