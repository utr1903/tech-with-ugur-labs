"""Tests of the Q4 mapping and its exact stiffness."""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import ELL_X, ELL_Z
from app.derive.q4 import derive_mapping_q4
from app.derive.symbols import XI1, XI2


def test_det_j_is_linear_and_a_bad_element_has_a_negative_corner() -> None:
    # Property: det J has no xi_1 xi_2 term; the re-entrant example has
    # det J < 0 at one corner.
    result = derive_mapping_q4().result
    det = sp.Poly(result["det_J"], XI1, XI2)
    assert det.total_degree() <= 1
    assert min(result["bad_corners"]) < 0


def test_rectangle_stiffness_is_symmetric_with_three_rigid_motions() -> None:
    # Property: the exact rectangle k_e is symmetric and has rank 5.
    k = derive_mapping_q4().result["stiffness_rectangle"]
    assert sp.simplify(k - k.T) == sp.zeros(8, 8)
    numbers = k.subs({ELL_X: 2, ELL_Z: 1, sp.Symbol("E", positive=True): 1})
    numbers = numbers.subs({sp.Symbol("ν", positive=True): sp.Rational(1, 4)})
    numbers = numbers.subs({sp.Symbol("b", positive=True): 1})
    assert numbers.rank() == 5


def test_distorted_gradients_are_rational_not_polynomial() -> None:
    # Property: on the distorted sample element psi_a,x has xi in its
    # denominator; on the parallelogram it does not.
    result = derive_mapping_q4().result
    assert result["distorted_gradient"].as_numer_denom()[1].has(XI1, XI2)
    assert not result["parallelogram_gradient"].as_numer_denom()[1].has(XI1, XI2)
