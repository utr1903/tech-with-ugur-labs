"""Tests for the statics check: end values of the forces balance the load."""

from __future__ import annotations

from dataclasses import replace

import pytest

from app.cases.model import Case
from app.checks.conftest import named
from app.checks.statics import check_statics
from app.solve.model import Solution
from app.symbols import P


@pytest.mark.parametrize("index", range(16))
def test_every_solution_balances(
    solved: tuple[tuple[Case, Solution], ...], index: int
) -> None:
    # Property: forces (and moments, for beams) balance exactly.
    case, solution = solved[index]
    lines = check_statics(case, solution)
    assert len(lines) == (1 if solution.theory == "bar" else 2)
    assert all(line.passed and line.value == "0" for line in lines)


def test_detail_names_the_reactions(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: the line says which reactions the balance involves.
    case, solution = named(solved, "beam-propped-uniform", "euler-bernoulli")
    assert "R_0, R_L, M_0" in check_statics(case, solution)[0].detail


def test_shifted_shear_fails(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: a shear force shifted by P breaks the moment balance.
    case, solution = named(solved, "beam-simple-uniform", "euler-bernoulli")
    fields = {**solution.fields, "V": solution.fields["V"] + P}
    lines = check_statics(case, replace(solution, fields=fields))
    assert not lines[1].passed
