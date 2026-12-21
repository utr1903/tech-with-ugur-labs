"""Tests of the link to part 1's Timoshenko beam."""

from __future__ import annotations

import sympy as sp

from app.derive.link import derive_part_1_link


def test_part_1_link_coefficients() -> None:
    # Property: the shear coefficient of the tip deflection is 0 for the root
    # slope condition and 3/2 (P L / (G A)) for the root section condition;
    # part 1's Timoshenko value is 6/5.
    result = derive_part_1_link().result
    assert result["shear_coefficient"] == {
        "root slope": 0,
        "root section": sp.Rational(3, 2),
    }
    assert result["timoshenko"] == sp.Rational(6, 5)
