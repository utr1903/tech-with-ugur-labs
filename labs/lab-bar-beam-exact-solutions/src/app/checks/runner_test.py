"""Tests for the runner that puts every check of one solution in order."""

from __future__ import annotations

from app.cases.model import Case
from app.checks.conftest import named
from app.checks.model import CheckLine
from app.checks.runner import run_checks
from app.logging_setup import Logger
from app.solve.model import Solution


def _kinds(lines: tuple[CheckLine, ...]) -> list[str]:
    """The check kinds of the lines in order, each kind once."""
    kinds: list[str] = []
    for line in lines:
        kind = line.check
        if kind not in kinds:
            kinds.append(kind)
    return kinds


def test_timoshenko_beam_runs_every_kind_in_order(
    solved: tuple[tuple[Case, Solution], ...], log: Logger
) -> None:
    # Property: residual, textbook, statics, limit, solve_bvp, sympy Beam, in order.
    case, solution = named(solved, "beam-simple-uniform", "timoshenko")
    lines = run_checks(case, solution, log=log)
    assert _kinds(lines) == ["residual", "textbook", "statics", "limit", "solve_bvp"]
    assert all(line.passed for line in lines)
    case, solution = named(solved, "beam-simple-uniform", "euler-bernoulli")
    lines = run_checks(case, solution, log=log)
    assert _kinds(lines) == [
        "residual",
        "textbook",
        "statics",
        "solve_bvp",
        "sympy Beam",
    ]
    assert all(line.passed for line in lines)


def test_bar_has_no_limit_or_beam_lines(
    solved: tuple[tuple[Case, Solution], ...], log: Logger
) -> None:
    # Property: a bar is checked by residual, textbook, statics, solve_bvp only.
    case, solution = named(solved, "bar-tip-force", "bar")
    lines = run_checks(case, solution, log=log)
    assert _kinds(lines) == ["residual", "textbook", "statics", "solve_bvp"]
