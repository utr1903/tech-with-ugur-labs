"""Tests for the residual check: it passes on true solutions and can fail."""

from __future__ import annotations

from dataclasses import replace

import pytest

from app.cases.model import Case
from app.checks.conftest import named
from app.checks.residual import check_residual
from app.solve.model import Solution


@pytest.mark.parametrize("index", range(16))
def test_every_solution_has_zero_residuals(
    solved: tuple[tuple[Case, Solution], ...], index: int
) -> None:
    # Property: each governing equation and boundary condition gives exactly 0.
    case, solution = solved[index]
    lines = check_residual(case, solution)
    assert lines
    assert all(line.passed and line.value == "0" for line in lines)


def test_one_line_per_equation_and_condition(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: the timoshenko cantilever has 2 equations and 4 conditions.
    case, solution = named(solved, "beam-cantilever-tip-force", "timoshenko")
    lines = check_residual(case, solution)
    assert [line.detail for line in lines[:2]] == [
        "(κGA (w' - φ))' + q",
        "(EI φ')' + κGA (w' - φ)",
    ]
    assert len(lines) == 2 + len(solution.conditions)


def test_doubled_deflection_fails(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: a deflection twice as large no longer satisfies the equation.
    case, solution = named(solved, "beam-cantilever-uniform", "euler-bernoulli")
    fields = {**solution.fields, "w": 2 * solution.fields["w"]}
    lines = check_residual(case, replace(solution, fields=fields))
    assert not lines[0].passed
    assert lines[0].value != "0"
