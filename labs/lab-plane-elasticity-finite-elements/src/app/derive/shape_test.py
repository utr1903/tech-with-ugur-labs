"""Tests of the T3 and Q4 shape functions solved from interpolation."""

from __future__ import annotations

import sympy as sp

from app.derive.shape import (
    Q4_NODES,
    T3_NODES,
    derive_shape_q4,
    derive_shape_t3,
)
from app.derive.symbols import XI1, XI2


def test_each_shape_function_is_one_at_its_node_and_zero_elsewhere() -> None:
    # Property: psi_a(xi^b) = delta_ab and sum psi_a = 1 for both elements.
    for derive, nodes in ((derive_shape_t3, T3_NODES), (derive_shape_q4, Q4_NODES)):
        result = derive().result
        for a, f in enumerate(result["psi"]):
            for b, (p, q) in enumerate(nodes):
                assert f.subs({XI1: p, XI2: q}) == int(a == b)
        assert result["partition"] == 1


def test_q4_functions_equal_the_one_formula() -> None:
    # Property: the solved Q4 functions equal (1 + xi_1^a xi_1)(1 + xi_2^a xi_2)/4.
    result = derive_shape_q4().result
    assert all(r == 0 for r in result["formula_residual"])
    assert result["gradients"].shape == (4, 2)
    assert sp.expand(result["gradients"][0, 0]) == sp.expand((XI2 - 1) / 4)
