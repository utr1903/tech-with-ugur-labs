"""Tests for the limit check: Timoshenko tends to Euler-Bernoulli."""

from __future__ import annotations

from dataclasses import replace

import pytest

from app.cases.model import Case
from app.checks.conftest import named
from app.checks.limits import check_limit
from app.solve.model import Solution

_BEAMS = [
    "beam-cantilever-tip-force",
    "beam-cantilever-uniform",
    "beam-simple-uniform",
    "beam-simple-midspan-force",
    "beam-fixed-fixed-uniform",
    "beam-propped-uniform",
]


@pytest.mark.parametrize("case", _BEAMS)
def test_every_beam_tends_to_euler_bernoulli(
    solved: tuple[tuple[Case, Solution], ...], case: str
) -> None:
    # Property: w, phi, M and V all tend to the slender solution.
    _, timoshenko = named(solved, case, "timoshenko")
    _, slender = named(solved, case, "euler-bernoulli")
    lines = check_limit(timoshenko, slender)
    assert [line.detail for line in lines][0] == "lim κGA→∞ w - w_EB"
    assert len(lines) == 4
    assert all(line.passed and line.value == "0" for line in lines)


def test_other_theories_have_no_limit_lines(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: only Timoshenko solutions are checked.
    _, slender = named(solved, "beam-simple-uniform", "euler-bernoulli")
    assert check_limit(slender, slender) == ()


def test_scaled_slender_field_fails(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: a slender deflection scaled by 2 is not the limit.
    _, timoshenko = named(solved, "beam-cantilever-uniform", "timoshenko")
    _, slender = named(solved, "beam-cantilever-uniform", "euler-bernoulli")
    fields = {**slender.fields, "w": 2 * slender.fields["w"]}
    lines = check_limit(timoshenko, replace(slender, fields=fields))
    assert not lines[0].passed
    assert all(line.passed for line in lines[1:])
