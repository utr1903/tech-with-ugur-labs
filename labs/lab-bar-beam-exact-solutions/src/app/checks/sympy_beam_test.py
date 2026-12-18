"""Tests for the SymPy Beam check: the library's beam agrees with ours."""

from __future__ import annotations

from dataclasses import replace

import pytest

from app.cases.model import Case
from app.checks.conftest import named
from app.checks.sympy_beam import check_sympy_beam
from app.solve.model import Solution

_EULER_BERNOULLI = [
    "beam-cantilever-tip-force",
    "beam-cantilever-uniform",
    "beam-simple-uniform",
    "beam-simple-midspan-force",
    "beam-fixed-fixed-uniform",
    "beam-propped-uniform",
]


@pytest.mark.parametrize("case", _EULER_BERNOULLI)
def test_euler_bernoulli_beams_agree_exactly(
    solved: tuple[tuple[Case, Solution], ...], case: str
) -> None:
    # Property: w equals SymPy's deflection at 17 points, difference exactly 0.
    pair_case, solution = named(solved, case, "euler-bernoulli")
    (line,) = check_sympy_beam(pair_case, solution)
    assert line.check == "sympy Beam"
    assert line.passed
    assert line.value == "0"
    assert line.detail.startswith("17 points")


def test_bars_and_timoshenko_beams_have_no_line(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: SymPy's Beam is Euler-Bernoulli, so other theories give ().
    case, bar = named(solved, "bar-tip-force", "bar")
    assert check_sympy_beam(case, bar) == ()
    case, timoshenko = named(solved, "beam-simple-uniform", "timoshenko")
    assert check_sympy_beam(case, timoshenko) == ()


def test_a_flipped_sign_fails(solved: tuple[tuple[Case, Solution], ...]) -> None:
    # Property: a deflection of the wrong sign leaves a nonzero difference.
    case, solution = named(solved, "beam-simple-uniform", "euler-bernoulli")
    fields = dict(solution.fields)
    fields["w"] = -fields["w"]
    (line,) = check_sympy_beam(case, replace(solution, fields=fields))
    assert not line.passed
    assert line.value != "0"
