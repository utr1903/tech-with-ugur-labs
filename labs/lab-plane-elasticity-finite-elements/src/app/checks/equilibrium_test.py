"""Tests for the equilibrium check."""

from __future__ import annotations

from dataclasses import replace

from app.cases import build_problem
from app.checks.conftest import SolutionOf
from app.checks.equilibrium import check_equilibrium
from app.logging_setup import Logger
from app.numeric.assembly import Traction
from app.numeric.solve import solve_problem


def test_equilibrium_check_passes_on_both_cantilevers(
    solution_of: SolutionOf,
) -> None:
    # Property: per-side resultants match the closed forms; reactions are zero.
    for case in ("cantilever-end-shear", "cantilever-end-moment"):
        for element in ("q4", "t3"):
            results = check_equilibrium(solution_of(case, element))
            assert [r.meshes for r in results][0] in ("4x4", "20x2")
            assert [r.passed for r in results] == [True, True, True]
            assert "rigid" in results[2].computed


def test_equilibrium_check_catches_shifted_load(log: Logger) -> None:
    # Property: a tip shear shifted 1 cm down changes the tip resultant and
    # leaves the loads unbalanced, so both lines fail.
    problem = build_problem("cantilever-end-shear", "q4", (2, 2))
    root, tip = problem.tractions

    def shifted(x: float, z: float) -> tuple[float, float]:
        return tip.value(x, z - 0.01)

    moved = replace(problem, tractions=(root, Traction("tip", shifted)))
    results = check_equilibrium(solve_problem(moved, log=log))
    assert [r.passed for r in results] == [True, False, False]
