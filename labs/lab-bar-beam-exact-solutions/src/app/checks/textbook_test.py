"""Tests for the handbook comparison and for the handbook's isolation."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import pytest

from app.cases.model import Case
from app.checks import handbook
from app.checks.conftest import named
from app.checks.handbook import HANDBOOK
from app.checks.textbook import check_textbook
from app.solve.model import Solution


@pytest.mark.parametrize("index", range(16))
def test_every_solution_matches_the_handbook(
    solved: tuple[tuple[Case, Solution], ...], index: int
) -> None:
    # Property: every solution has textbook lines and all differences are 0.
    _, solution = solved[index]
    lines = check_textbook(solution)
    assert len(lines) >= 1
    assert all(line.passed and line.value == "0" for line in lines)


def test_handbook_has_all_sixteen_keys(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: the handbook covers exactly the solved (case, theory) pairs.
    assert set(HANDBOOK) == {(c.name, s.theory) for c, s in solved}


def test_midspan_curve_stops_at_the_load(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: the midspan curve is compared only up to L/2.
    _, solution = named(solved, "beam-simple-midspan-force", "euler-bernoulli")
    curve = [e for e in HANDBOOK[(solution.case, solution.theory)] if e.at is None]
    assert [str(e.valid_until) for e in curve] == ["L/2"]


def test_wrong_sign_deflection_fails(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: a deflection with the wrong sign differs from the handbook.
    _, solution = named(solved, "beam-simple-uniform", "euler-bernoulli")
    fields = {**solution.fields, "w": -solution.fields["w"]}
    lines = check_textbook(replace(solution, fields=fields))
    assert not any(line.passed for line in lines)


def test_handbook_imports_only_sympy_and_symbols() -> None:
    # Property: the answer sheet cannot reach the solver or the catalogue.
    tree = ast.parse(Path(handbook.__file__).read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    allowed = {"__future__", "collections.abc", "dataclasses", "sympy", "app.symbols"}
    assert modules <= allowed
