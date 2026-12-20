"""Checks for the element stiffness matrix and load vector."""

from __future__ import annotations

import numpy as np

from app.numeric.element import element_load, element_stiffness
from app.numeric.poly import Poly, evaluate
from app.numeric.quadrature import RULES, rule_for

EA = 2.0e6
Q = 3.0


def test_linear_constant_ea_matrix() -> None:
    # Property: k_e = EA/l [[1,-1],[-1,1]] for the element [0.3, 1.0].
    stiffness = Poly((EA,))
    rule = rule_for(1, stiffness, Poly((0.0,)))
    k = element_stiffness(0.3, 1.0, 1, stiffness, rule)
    expected = EA / 0.7 * np.array([[1.0, -1.0], [-1.0, 1.0]])
    assert np.allclose(k, expected, rtol=1e-12, atol=0.0)


def test_quadratic_constant_ea_matrix() -> None:
    # Property: k_e = EA/(3l) [[7,-8,1],[-8,16,-8],[1,-8,7]], f_e = q l/6 [1,4,1].
    stiffness, load = Poly((EA,)), Poly((Q,))
    rule = rule_for(2, stiffness, load)
    k = element_stiffness(0.3, 1.0, 2, stiffness, rule)
    pattern = np.array([[7.0, -8.0, 1.0], [-8.0, 16.0, -8.0], [1.0, -8.0, 7.0]])
    assert np.allclose(k, EA / (3 * 0.7) * pattern, rtol=1e-12, atol=0.0)
    f = element_load(0.3, 1.0, 2, load, rule)
    assert np.allclose(f, Q * 0.7 / 6 * np.array([1.0, 4.0, 1.0]), rtol=1e-12)


def test_linear_taper_uses_element_mean_stiffness() -> None:
    # Property: the taper element [0.3, 1.0] equals the constant matrix with EA(0.65).
    taper = Poly((EA, -EA * 0.5))
    rule = rule_for(1, taper, Poly((0.0,)))
    k = element_stiffness(0.3, 1.0, 1, taper, rule)
    mean = evaluate(taper, (0.3 + 1.0) / 2)
    expected = mean / 0.7 * np.array([[1.0, -1.0], [-1.0, 1.0]])
    assert np.allclose(k, expected, rtol=1e-12, atol=0.0)


def test_linear_ramp_load_on_offset_element() -> None:
    # Property: f_e of q = x on [0.3, 1.0] is the exact integral of x psi_a.
    load = Poly((0.0, 1.0))
    f = element_load(0.3, 1.0, 1, load, RULES[2])
    # psi_1 = (1 - x)/0.7, psi_2 = (x - 0.3)/0.7; integrals in closed form
    int_x2 = (1.0**3 - 0.3**3) / 3
    int_x = (1.0**2 - 0.3**2) / 2
    assert np.isclose(f[0], (int_x - int_x2) / 0.7, rtol=1e-12)
    assert np.isclose(f[1], (int_x2 - 0.3 * int_x) / 0.7, rtol=1e-12)


def test_element_matrix_is_symmetric_to_the_last_bit() -> None:
    # Property: k_ab == k_ba exactly on an offset element, for the taper at p=2.
    taper = Poly((1.05e9, -0.525e9))
    matrix = element_stiffness(0.3, 1.0, 2, taper, rule_for(2, taper, Poly((0.0,))))
    assert (matrix == matrix.T).all()
