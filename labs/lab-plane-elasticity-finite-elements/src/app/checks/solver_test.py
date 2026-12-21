"""Tests for the solver check."""

from __future__ import annotations

from dataclasses import replace

from app.cases import CASE_NAMES
from app.checks.conftest import SolutionOf
from app.checks.solver import check_solver


def test_solver_check_passes_on_every_case(solution_of: SolutionOf) -> None:
    # Property: all six solver lines hold for every case on both elements.
    for case in CASE_NAMES:
        for element in ("q4", "t3"):
            results = check_solver(solution_of(case, element))
            assert len(results) == 6
            assert all(r.passed for r in results), [r.computed for r in results]


def test_solver_check_names_the_refused_column(solution_of: SolutionOf) -> None:
    # Property: Cholesky of K before supports is refused at a named column.
    refused = check_solver(solution_of("cantilever-end-shear", "q4"))[2]
    assert refused.computed.startswith("Cholesky of K before supports refused")
    assert refused.shown == f"column {int(refused.value)}"
    assert refused.value >= 1


def test_solver_check_catches_asymmetric_k(solution_of: SolutionOf) -> None:
    # Property: one entry of K nudged off its mirror fails the symmetry line.
    solution = solution_of("patch", "q4")
    k = solution.stiffness_matrix.copy()
    k[0, 1] *= 1.0 + 1e-6
    first = check_solver(replace(solution, stiffness_matrix=k))[0]
    assert first.computed == "largest |K_ij - K_ji|"
    assert not first.passed


def test_solver_check_catches_a_wrong_displacement(solution_of: SolutionOf) -> None:
    # Property: a free displacement off by 1e-6 fails the NumPy and residual lines.
    solution = solution_of("cantilever-end-moment", "t3")
    d = solution.displacements.copy()
    d[solution.free[0]] *= 1.0 + 1e-6
    results = check_solver(replace(solution, displacements=d))
    assert [r.passed for r in results[4:]] == [False, False]
