"""Tests for the handbook comparison and for the handbook's isolation."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import pytest
import sympy as sp

from app.cases.model import Case
from app.checks import handbook
from app.checks.conftest import named
from app.checks.handbook import HANDBOOK
from app.checks.textbook import check_textbook
from app.solve.model import Solution
from app.symbols import EI, L, P, X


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
    # Property: the midspan curve has a left and a right half.
    _, solution = named(solved, "beam-simple-midspan-force", "euler-bernoulli")
    curve = [e for e in HANDBOOK[(solution.case, solution.theory)] if e.at is None]
    assert [(str(e.valid_from), str(e.valid_until)) for e in curve] == [
        ("None", "L/2"),
        ("L/2", "L"),
    ]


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


@pytest.mark.parametrize("half", [0, 1])
def test_perturbed_midspan_half_fails(
    solved: tuple[tuple[Case, Solution], ...], half: int
) -> None:
    # Property: each half of the midspan curve is compared, so each can fail.
    _, solution = named(solved, "beam-simple-midspan-force", "euler-bernoulli")
    fields = dict(solution.fields)
    # the bump is added on one half only: the bracket <x - L/2>^0 is 0 / 1
    bump = P * X**2 * (L - X) / EI
    if half == 0:
        fields["w"] = fields["w"] - bump * (1 - sp.SingularityFunction(X, L / 2, 0))
    else:
        fields["w"] = fields["w"] + bump * sp.SingularityFunction(X, L / 2, 0)
    lines = check_textbook(replace(solution, fields=fields))
    assert not lines[half].passed


def test_propped_timoshenko_midspan_is_listed(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: the propped Timoshenko beam has reaction and midspan entries.
    _, solution = named(solved, "beam-propped-uniform", "timoshenko")
    assert [line.detail for line in check_textbook(solution)] == [
        "R_L - handbook",
        "w(L/2) - handbook",
    ]
