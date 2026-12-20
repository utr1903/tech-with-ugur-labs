"""Checks for the exact fields and their shift by a rigid motion."""

from __future__ import annotations

import pytest

from app.cases import CASE_NAMES, build_problem
from app.key import exact_for, shifted_exact
from app.logging_setup import Logger
from app.numeric.solve import solve_problem


@pytest.mark.parametrize("case", CASE_NAMES)
def test_shifted_exact_meets_the_supports(case: str, log: Logger) -> None:
    # Property: the shifted field equals the prescribed value at every fixed dof.
    solution = solve_problem(build_problem(case, "q4", None), log=log)
    shifted = shifted_exact(solution)
    mesh = solution.problem.mesh
    for dof in solution.fixed:
        node, component = divmod(dof, 2)
        x, z = mesh.nodes[node, 0], mesh.nodes[node, 1]
        field = (shifted.u, shifted.w)[component]
        assert field(x, z) == pytest.approx(solution.problem.prescribed[dof], abs=1e-15)


def test_the_patch_field_is_returned_unshifted(log: Logger) -> None:
    # Property: the patch fixes all rigid motion itself, so nothing is added to it.
    solution = solve_problem(build_problem("patch", "q4", None), log=log)
    shifted, exact = shifted_exact(solution), exact_for(solution.problem)
    assert shifted.u(0.1, 0.05) == exact.u(0.1, 0.05)
    assert shifted.w(0.1, 0.05) == exact.w(0.1, 0.05)
