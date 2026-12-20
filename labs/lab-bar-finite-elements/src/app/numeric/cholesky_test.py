"""Checks for the hand-written Cholesky factorisation and substitutions."""

from __future__ import annotations

import numpy as np
import pytest

from app.cases import case_named
from app.errors import NotPositiveDefiniteError
from app.numeric.assembly import assemble
from app.numeric.cholesky import backward, factor, forward
from app.numeric.crosscheck import numpy_cholesky, numpy_solve
from app.numeric.mesh import uniform_mesh
from app.numeric.quadrature import rule_for


def test_cholesky_of_worked_3x3() -> None:
    # Property: K = [[4,2,2],[2,5,3],[2,3,6]] factors into [[2,0,0],[1,2,0],[1,1,2]].
    k = np.array([[4.0, 2.0, 2.0], [2.0, 5.0, 3.0], [2.0, 3.0, 6.0]])
    expected = np.array([[2.0, 0.0, 0.0], [1.0, 2.0, 0.0], [1.0, 1.0, 2.0]])
    assert np.allclose(factor(k), expected, rtol=1e-14, atol=0.0)


def test_unsupported_matrix_is_refused() -> None:
    # Property: the unsupported 2-element matrix has a zero pivot in column 3.
    k = np.array([[1.0, -1.0, 0.0], [-1.0, 2.0, -1.0], [0.0, -1.0, 1.0]])
    with pytest.raises(NotPositiveDefiniteError) as raised:
        factor(k)
    assert raised.value.column == 3


def test_rounding_size_pivot_is_refused() -> None:
    # Property: a pivot of rounding size (1e-13 of K_jj) is refused as well as zero.
    k = np.array([[1.0, 1.0], [1.0, 1.0 + 1e-13]])
    with pytest.raises(NotPositiveDefiniteError) as raised:
        factor(k)
    assert raised.value.column == 2


def test_zero_unknowns() -> None:
    # Property: a 0x0 matrix factors to 0x0 and the substitutions return length 0.
    c = factor(np.zeros((0, 0)))
    assert c.shape == (0, 0)
    assert forward(c, np.zeros(0)).shape == (0,)
    assert backward(c, np.zeros(0)).shape == (0,)
    assert numpy_cholesky(np.zeros((0, 0))).shape == (0, 0)
    assert numpy_solve(np.zeros((0, 0)), np.zeros(0)).shape == (0,)


def test_cholesky_matches_numpy_on_64_quadratic_elements() -> None:
    # Property: factor and the two substitutions agree with NumPy to 1e-9 relative.
    case = case_named("bar-taper-tip-force")
    mesh = uniform_mesh(case.length, 64, 2)
    k, f = assemble(mesh, case, rule_for(2, case.stiffness, case.load))
    k, f = k[1:, 1:], f[1:]
    c = factor(k)
    assert np.allclose(c, numpy_cholesky(k), rtol=1e-9, atol=1e-9 * np.max(c))
    d = backward(c, forward(c, f))
    assert np.allclose(d, numpy_solve(k, f), rtol=1e-9, atol=0.0)
