"""Tests for the error norms and the energies."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from app.cases import build_problem
from app.logging_setup import Logger
from app.numeric.energy import strain_energy
from app.numeric.norms import exact_energy, norm_rule, relative_errors
from app.numeric.rigid import rigid_vectors
from app.numeric.solve import FeSolution, solve_problem

SHEAR = "cantilever-end-shear"


def _solve(element: str, mesh: tuple[int, int], log: Logger) -> FeSolution:
    return solve_problem(build_problem(SHEAR, element, mesh), log=log)


def test_norm_rule_sizes_and_areas() -> None:
    # Property: 16 points on both; weights sum to the reference area 4 and 1/2.
    assert len(norm_rule("q4").points) == 16
    assert sum(norm_rule("q4").weights) == pytest.approx(4.0)
    assert len(norm_rule("t3").points) == 16
    assert sum(norm_rule("t3").weights) == pytest.approx(0.5)


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_errors_invariant_under_rigid_motion(element: str, log: Logger) -> None:
    # Property: adding any rigid vector to d leaves both errors unchanged.
    sol = _solve(element, (4, 4), log)
    before = relative_errors(sol)
    tau1, tau2, theta = rigid_vectors(sol.problem.mesh)
    moved = dataclasses.replace(
        sol, displacements=sol.displacements + 1e-4 * tau1 - 2e-4 * tau2 + 3e-3 * theta
    )
    after = relative_errors(moved)
    assert after.l2 == pytest.approx(before.l2, rel=1e-8)
    assert after.energy == pytest.approx(before.energy, rel=1e-8)


def test_errors_detect_perturbation(log: Logger) -> None:
    # Property: bumping one node's u by 5 % of its size raises both errors.
    sol = _solve("q4", (4, 4), log)
    before = relative_errors(sol)
    d = sol.displacements.copy()
    d[2 * 12] += 0.05 * np.abs(d).max()
    after = relative_errors(dataclasses.replace(sol, displacements=d))
    assert after.l2 > 1.2 * before.l2
    assert after.energy > 1.2 * before.energy


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_energy_bound_and_rise(element: str, log: Logger) -> None:
    # Property: U_h <= U (1 + 1e-10) on 2x2, 4x4, 8x8, and U_h rises with refinement.
    energies = []
    for mesh in ((2, 2), (4, 4), (8, 8)):
        sol = _solve(element, mesh, log)
        energies.append(strain_energy(sol))
        assert energies[-1] <= exact_energy(sol) * (1 + 1e-10)
    assert energies[0] < energies[1] < energies[2]
