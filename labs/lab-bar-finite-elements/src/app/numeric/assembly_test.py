"""Checks for the assembly of K and f."""

from __future__ import annotations

import numpy as np

from app.cases import BarCase, case_named
from app.numeric.assembly import assemble
from app.numeric.mesh import uniform_mesh
from app.numeric.poly import Poly
from app.numeric.quadrature import rule_for


def test_two_element_assembly_by_hand() -> None:
    # Property: 2 linear elements with EA/l = 1 give [[1,-1,0],[-1,2,-1],[0,-1,1]].
    case = BarCase(
        name="unit",
        title="unit",
        length=2.0,
        stiffness=Poly((1.0,)),
        load=Poly((0.0,)),
        end_force=0.0,
        fixed_right=False,
        key_parameters={},
    )
    mesh = uniform_mesh(2.0, 2, 1)
    k, f = assemble(mesh, case, rule_for(1, case.stiffness, case.load))
    expected = np.array([[1.0, -1.0, 0.0], [-1.0, 2.0, -1.0], [0.0, -1.0, 1.0]])
    assert np.allclose(k, expected, rtol=1e-14, atol=0.0)
    assert np.allclose(f, 0.0)


def test_end_force_lands_on_the_last_node() -> None:
    # Property: the tip force is added to the last entry of f and nowhere else.
    case = case_named("bar-tip-force")
    mesh = uniform_mesh(case.length, 3, 2)
    _, f = assemble(mesh, case, rule_for(2, case.stiffness, case.load))
    assert f[-1] == case.end_force
    assert np.allclose(f[:-1], 0.0)


def test_quadratic_load_sums_to_the_total_load() -> None:
    # Property: f adds up to q L for a uniform load on 5 quadratic elements.
    case = case_named("bar-own-weight")
    mesh = uniform_mesh(case.length, 5, 2)
    _, f = assemble(mesh, case, rule_for(2, case.stiffness, case.load))
    total = 0.0
    for value in f:
        total += value
    assert abs(total - case.load.coefficients[0] * case.length) < 1e-9
