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


def _block(k: sp.Matrix, a: int, b: int) -> sp.Matrix:
    """The 2 x 2 block of k_e coupling node a to node b, nodes from 1."""
    return k[2 * a - 2 : 2 * a, 2 * b - 2 : 2 * b]


def test_node_1_blocks_give_the_whole_rectangle_stiffness() -> None:
    # Property: every block k_e(a, b) is a mirror image T k_e(1, g(b)) T of a
    # node-1 block, g the mirror taking a to 1: the printed claim holds.
    k = derive_mapping_q4().result["stiffness_rectangle"]
    # per node a: the mirror (a node permutation) that takes a to node 1, and T
    mirrors = {
        1: ((1, 2, 3, 4), sp.diag(1, 1)),
        2: ((2, 1, 4, 3), sp.diag(-1, 1)),
        3: ((3, 4, 1, 2), sp.diag(-1, -1)),
        4: ((4, 3, 2, 1), sp.diag(1, -1)),
    }
    for a, (image, t) in mirrors.items():
        for b in range(1, 5):
            mirrored = t * _block(k, 1, image[b - 1]) * t
            assert sp.simplify(_block(k, a, b) - mirrored) == sp.zeros(2, 2)
