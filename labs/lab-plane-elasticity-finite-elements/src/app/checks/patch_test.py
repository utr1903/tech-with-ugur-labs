"""Tests for the patch check."""

from __future__ import annotations

from dataclasses import replace

from app.checks.conftest import SolutionOf
from app.checks.patch import check_patch


def test_patch_check_passes_on_both_elements(solution_of: SolutionOf) -> None:
    # Property: nodal and Gauss-point stress errors are at rounding for T3 and Q4.
    for element in ("q4", "t3"):
        results = check_patch(solution_of("patch", element))
        assert [r.passed for r in results] == [True, True]


def test_patch_check_catches_perturbed_d(solution_of: SolutionOf) -> None:
    # Property: an interior displacement off by 1e-6 of the largest fails both lines.
    solution = solution_of("patch", "q4")
    d = solution.displacements.copy()
    d[2 * 5] += 1e-6 * abs(d).max()
    results = check_patch(replace(solution, displacements=d))
    assert [r.passed for r in results] == [False, False]
