"""Checks for the number text of a graph."""

from __future__ import annotations

import pytest

from app.figures.graph import value_text


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (9.5238e-3, "$0.00952$"),
        (-3.3333, "$-3.33$"),
        (1.83e-7, r"$1.83 \times 10^{-7}$"),
    ],
)
def test_values_keep_three_significant_digits(value: float, text: str) -> None:
    # Property: three digits, and an exponent instead of a long run of zeros.
    assert value_text(value) == text
