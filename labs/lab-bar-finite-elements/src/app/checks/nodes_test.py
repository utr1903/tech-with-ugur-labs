"""Tests for the exact-nodes check."""

from __future__ import annotations

from dataclasses import replace

from app.checks.conftest import Corrupt, CorruptSolution, StudyOf
from app.checks.nodes import check_nodes
from app.numeric.norms import relative_errors
from app.numeric.solve import FeSolution
from app.study.converge import MeshResult


def test_nodes_check_passes_on_the_real_study(study_of: StudyOf) -> None:
    # Property: constant EA is exact at the nodes and the taper is not, at both degrees.
    for name in ("bar-own-weight", "bar-fixed-fixed-ramp", "bar-taper-tip-force"):
        for order in (1, 2):
            (result,) = check_nodes(study_of(name, order))
            assert result.passed
            assert result.shown


def test_nodes_check_catches_taper_claimed_exact(
    study_of: StudyOf, corrupt: Corrupt
) -> None:
    # Property: a taper whose nodal error reads 0 fails its floor.
    def exact(result: MeshResult) -> MeshResult:
        return replace(result, errors=replace(result.errors, nodal=0.0))

    (result,) = check_nodes(corrupt(study_of("bar-taper-tip-force", 2), exact))
    assert not result.passed


def test_nodes_check_catches_a_perturbed_d(study_of: StudyOf, corrupt: Corrupt) -> None:
    # Property: one nodal value moved 1e-6 of max|u| fails the constant-EA limit.
    def perturb(result: MeshResult) -> MeshResult:
        solution: FeSolution = result.solution
        d = solution.displacements.copy()
        d[-1] += 1e-6 * float(abs(d).max())
        moved = replace(solution, displacements=d)
        return replace(result, solution=moved, errors=relative_errors(moved))

    (result,) = check_nodes(corrupt(study_of("bar-own-weight", 2), perturb))
    assert not result.passed


def test_nodes_check_keeps_solution_untouched(
    study_of: StudyOf, corrupt_solution: CorruptSolution
) -> None:
    # Property: an identity corruption leaves the check passing.
    study = corrupt_solution(study_of("bar-own-weight", 1), lambda s: s)
    assert check_nodes(study)[0].passed
