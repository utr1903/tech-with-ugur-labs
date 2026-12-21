"""Checks for the table of numbered equations."""

from __future__ import annotations

from app.equations import EQUATIONS


def test_equation_keys() -> None:
    # Property: the keys are exactly 33 to 59, the numbers this lab owns.
    assert set(EQUATIONS) == set(range(33, 60))


def test_every_equation_has_text() -> None:
    # Property: every entry is a non-empty single line of plain text.
    assert all(text and "\n" not in text for text in EQUATIONS.values())
