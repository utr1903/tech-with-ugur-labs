"""Tests of the edge and body load vectors."""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import AREA_E, BETA_X, ELL, ELL_X, ELL_Z, traction
from app.derive.loads import derive_body_load, derive_edge_load
from app.derive.symbols import B


def test_uniform_edge_load_splits_in_half_and_linear_in_thirds_and_sixths() -> None:
    # Property: uniform tbar gives tbar b ell / 2 per node; linear gives
    # b ell (2 t_1 + t_2)/6 and b ell (t_1 + 2 t_2)/6.
    result = derive_edge_load().result
    t = sp.Symbol("tbar_x", real=True)
    assert sp.simplify(result["uniform"][0] - t * B * ELL / 2) == 0
    t1, t2 = traction("x", 1), traction("x", 2)
    assert sp.simplify(result["linear"][0] - B * ELL * (2 * t1 + t2) / 6) == 0
    assert sp.simplify(result["linear"][2] - B * ELL * (t1 + 2 * t2) / 6) == 0


def test_body_load_gives_a_third_on_a_triangle_and_a_quarter_on_a_rectangle() -> None:
    # Property: constant beta_x gives beta_x b A_e / 3 per T3 node and
    # beta_x b ell_x ell_z / 4 per rectangle node.
    result = derive_body_load().result
    for a in range(3):
        assert sp.simplify(result["t3"][2 * a] - BETA_X * B * AREA_E / 3) == 0
    for a in range(4):
        assert (
            sp.simplify(result["rectangle"][2 * a] - BETA_X * B * ELL_X * ELL_Z / 4)
            == 0
        )
