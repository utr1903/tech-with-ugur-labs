"""The tie between the two sides: derived D against the hand-written D.

Lives outside both packages, so neither side imports the other.
"""

from __future__ import annotations

import numpy as np
import pytest
import sympy as sp

from app.derive.plane import derive_plane_strain, derive_plane_stress
from app.derive.symbols import LAM_BAR, NU, E
from app.derive.tensors import derive_elasticity
from app.numeric.tensors import Material, plane_strain_matrix, plane_stress_matrix

STEEL = Material(youngs_modulus=210e9, poisson=0.3)
NUMBERS = {E: sp.Integer(210 * 10**9), NU: sp.Rational(3, 10)}


def _in_numbers(d: sp.Matrix) -> list[list[float]]:
    """D with lambda-bar, lambda and mu replaced by steel's E and nu."""
    lame = derive_elasticity().result["lame"]
    lam_bar = derive_plane_stress().result["lambda_bar"]
    exact = d.subs(LAM_BAR, lam_bar).subs(lame).subs(NUMBERS)
    return [[float(exact[r, c]) for c in range(3)] for r in range(3)]


def _assert_equal(derived: list[list[float]], loops: np.ndarray) -> None:
    """Every entry of the two 3 x 3 matrices equal to 1e-14 relative."""
    for r in range(3):
        for c in range(3):
            assert derived[r][c] == pytest.approx(loops[r, c], rel=1e-14, abs=0.0)


def test_derived_plane_stress_equals_numeric() -> None:
    # Property: the derived plane-stress D (39) equals the loops' to 1e-14 relative.
    derived = _in_numbers(derive_plane_stress().result["D"])
    _assert_equal(derived, plane_stress_matrix(STEEL))


def test_derived_plane_strain_equals_numeric() -> None:
    # Property: the derived plane-strain D (40) equals the loops' to 1e-14 relative.
    derived = _in_numbers(derive_plane_strain().result["D"])
    _assert_equal(derived, plane_strain_matrix(STEEL))
