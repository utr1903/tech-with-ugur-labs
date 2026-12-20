"""Tests for the solver check."""

from __future__ import annotations

from dataclasses import replace

from app.checks.conftest import CorruptSolution, StudyOf
from app.checks.solver import check_solver
from app.numeric.solve import FeSolution


def test_solver_check_passes_on_the_real_study(study_of: StudyOf) -> None:
    # Property: every solver line holds for the taper at both degrees.
    for order in (1, 2):
        results = check_solver(study_of("bar-taper-tip-force", order))
        assert all(r.passed for r in results)
        assert len(results) == (7 if order == 1 else 6)


def test_solver_check_catches_asymmetric_k(
    study_of: StudyOf, corrupt_solution: CorruptSolution
) -> None:
    # Property: one entry of K nudged off its mirror fails the symmetry line.
    def skew(solution: FeSolution) -> FeSolution:
        k = solution.stiffness_matrix.copy()
        k[0, 1] *= 1.0 + 1e-6
        return replace(solution, stiffness_matrix=k)

    study = corrupt_solution(study_of("bar-own-weight", 2), skew)
    first = check_solver(study)[0]
    assert first.computed == "largest |K_ij - K_ji|"
    assert not first.passed


def test_solver_check_catches_a_wrong_factor(
    study_of: StudyOf, corrupt_solution: CorruptSolution
) -> None:
    # Property: a factor C off by one entry fails the C-against-NumPy line.
    def nudge(solution: FeSolution) -> FeSolution:
        c = solution.factor.copy()
        if c.size:
            c[0, 0] *= 1.001
        return replace(solution, factor=c)

    study = corrupt_solution(study_of("bar-own-weight", 1), nudge)
    failed = [r for r in check_solver(study) if not r.passed]
    assert any("C_numpy" in r.computed for r in failed)
