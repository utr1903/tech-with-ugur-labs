"""Tests for the error norms and the energies."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from app import reference as ref
from app.cases import build_problem
from app.logging_setup import Logger
from app.numeric.energy import strain_energy
from app.numeric.norms import exact_energy, norm_rule, relative_errors
from app.numeric.rigid import rigid_vectors
from app.numeric.solve import FeSolution, solve_problem

SHEAR = "cantilever-end-shear"
MOMENT = "cantilever-end-moment"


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


def _beam_energy(case: str) -> float:
    """U of the case by beam theory, with no finite element in sight."""
    e, i = ref.YOUNGS_MODULUS, ref.SECOND_MOMENT
    if case == MOMENT:
        m, length = ref.END_MOMENT, ref.MOMENT_LENGTH
        return m**2 * length / (2 * e * i)
    p, length = ref.END_SHEAR, ref.SHEAR_LENGTH
    g = e / (2 * (1 + ref.POISSON))
    area = ref.WIDTH * ref.HEIGHT
    # Bending, integral of M(x)^2 / (2 E I), plus the parabolic shear's
    # integral of tau^2 / (2 G) over the section: (6/5) P^2 L / (2 G A).
    return p**2 * length**3 / (6 * e * i) + 0.6 * p**2 * length / (g * area)


@pytest.mark.parametrize("element", ["t3", "q4"])
@pytest.mark.parametrize("case", [MOMENT, SHEAR])
def test_exact_energy_matches_beam_formulas(
    case: str, element: str, log: Logger
) -> None:
    # Property: U by the norm rule equals the closed-form beam energy to 1e-12.
    sol = solve_problem(build_problem(case, element, (2, 2)), log=log)
    assert exact_energy(sol) == pytest.approx(_beam_energy(case), rel=1e-12, abs=0)
