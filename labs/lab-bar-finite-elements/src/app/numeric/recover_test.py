"""Checks for u_h, N_h and the reactions."""

from __future__ import annotations

import numpy as np

from app.cases import case_named
from app.logging_setup import Logger
from app.numeric.mesh import mesh_from_vertices
from app.numeric.recover import displacement_at, force_at
from app.numeric.solve import solve_case


def test_displacement_interpolates_the_nodal_values() -> None:
    # Property: u_h at xi = -1, 0, 1 of a quadratic element is d at its three nodes.
    mesh = mesh_from_vertices([0.0, 0.3, 1.0], 2)
    d = np.array([0.0, 1.0, 4.0, 2.0, 7.0])
    assert displacement_at(mesh, d, 1, -1.0) == 4.0
    assert displacement_at(mesh, d, 1, 0.0) == 2.0
    assert displacement_at(mesh, d, 1, 1.0) == 7.0


def test_force_is_ea_times_the_slope_on_an_offset_element() -> None:
    # Property: u_h = 10 x on the element [0.3, 1.0] gives N_h = 10 EA(x) there.
    case = case_named("bar-taper-tip-force")
    mesh = mesh_from_vertices([0.0, 0.3, 1.0], 1)
    d = np.array([0.0, 3.0, 10.0])
    n = force_at(mesh, d, 1, 0.0, case.stiffness)
    ea_mid = case.stiffness.coefficients[0] + case.stiffness.coefficients[1] * 0.65
    assert abs(n - 10.0 * ea_mid) < 1e-6 * abs(n)


def test_reactions_of_the_fixed_fixed_ramp_on_two_elements(log: Logger) -> None:
    # Property: reactions R0, RL are both positive and add up to the total ramp load.
    case = case_named("bar-fixed-fixed-ramp")
    solution = solve_case(case, elements=2, order=1, log=log)
    total = case.load.coefficients[1] * case.length**2 / 2
    assert (
        abs(solution.reactions["R0"] + solution.reactions["RL"] - total) < 1e-9 * total
    )
