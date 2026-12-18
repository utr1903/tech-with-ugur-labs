"""Tests for the residual check: it passes on true solutions and can fail."""

from __future__ import annotations

from dataclasses import replace

import pytest

from app.cases.model import Case
from app.checks.conftest import named
from app.checks.model import CheckLine
from app.checks.residual import check_residual
from app.solve.model import Solution
from app.symbols import L, P, X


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
    # 2 governing equations, 4 relations ((5), (6), (10), (11)), 4 conditions
    assert len(lines) == 10


def test_doubled_deflection_fails(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: a deflection twice as large no longer satisfies the equation.
    case, solution = named(solved, "beam-cantilever-uniform", "euler-bernoulli")
    fields = {**solution.fields, "w": 2 * solution.fields["w"]}
    lines = check_residual(case, replace(solution, fields=fields))
    assert not lines[0].passed
    assert lines[0].value != "0"


def _failed(lines: tuple[CheckLine, ...]) -> list[str]:
    """The details of the lines that did not pass."""
    return [line.detail for line in lines if not line.passed]


@pytest.mark.parametrize(
    ("case_name", "theory", "field", "shift", "expected"),
    [
        (
            "beam-simple-uniform",
            "euler-bernoulli",
            "M",
            7 * X * (L - X),
            "M + EI w'' (8)",
        ),
        ("beam-simple-uniform", "euler-bernoulli", "phi", X * (L - X), "φ - w'"),
        ("beam-simple-uniform", "euler-bernoulli", "V", P, "M' - V (6)"),
        ("beam-simple-uniform", "timoshenko", "phi", X * (L - X), "M + EI φ' (10)"),
        ("beam-simple-uniform", "timoshenko", "V", P, "V - κGA (w' - φ) (11)"),
        ("bar-own-weight", "bar", "N", X * (L - X), "N - EA u' (4)"),
    ],
)
def test_perturbed_section_force_fails(
    solved: tuple[tuple[Case, Solution], ...],
    case_name: str,
    theory: str,
    field: str,
    shift: object,
    expected: str,
) -> None:
    # Property: each interior field is tied to the displacements by a relation.
    case, solution = named(solved, case_name, theory)
    fields = {**solution.fields, field: solution.fields[field] + shift}
    failed = _failed(check_residual(case, replace(solution, fields=fields)))
    assert expected in failed


def test_shifted_deflection_fails_the_boundary_line(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: a deflection shifted by a constant breaks w(0) = 0.
    case, solution = named(solved, "beam-simple-uniform", "euler-bernoulli")
    fields = {**solution.fields, "w": solution.fields["w"] + P}
    assert "w(0)" in _failed(check_residual(case, replace(solution, fields=fields)))
