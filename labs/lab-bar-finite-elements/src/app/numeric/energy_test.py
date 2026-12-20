"""Tests for the strain energy."""

from __future__ import annotations

import pytest

from app.cases import case_named
from app.logging_setup import Logger
from app.numeric.energy import exact_energy, strain_energy
from app.numeric.solve import solve_case


def test_tip_force_energy_is_exact(log: Logger) -> None:
    # Property: tip force, U = P^2 L / (2 EA), reached by U_h on any mesh.
    case = case_named("bar-tip-force")
    expected = case.end_force**2 * case.length / (2 * case.stiffness.coefficients[0])
    assert exact_energy(case) == pytest.approx(expected, rel=1e-13)
    solution = solve_case(case, elements=3, order=1, log=log)
    assert strain_energy(solution) == pytest.approx(expected, rel=1e-12)
