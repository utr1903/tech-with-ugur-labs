"""Tests for the solve_bvp check: every solution agrees with the solver."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from app.cases.catalogue import all_solutions, case_named, solve_case
from app.cases.model import Case
from app.checks.bvp import check_bvp, exact_states
from app.checks.bvp_systems import build_system, span_grid
from app.checks.model import CheckLine
from app.logging_setup import Logger, get_logger
from app.reference.section import REFERENCE, numbers
from app.solve.model import Solution

type Pair = tuple[Case, Solution]


def _pairs() -> list[Pair]:
    """The sixteen solved pairs, once per test session."""
    return list(all_solutions(log=get_logger()))


_PAIRS = _pairs()
_IDS = [f"{c.name}-{s.theory}" for c, s in _PAIRS]


@pytest.fixture(scope="module")
def lines() -> dict[str, tuple[CheckLine, ...]]:
    """The solve_bvp lines of every solution, computed once."""
    log = get_logger()
    return {i: check_bvp(c, s, log=log) for i, (c, s) in zip(_IDS, _PAIRS, strict=True)}


@pytest.mark.parametrize("key", _IDS)
def test_every_solution_agrees_with_solve_bvp(
    lines: dict[str, tuple[CheckLine, ...]], key: str
) -> None:
    # Property: each field differs from solve_bvp by less than 1e-6.
    assert lines[key]
    for line in lines[key]:
        assert line.check == "solve_bvp"
        assert line.passed, line
        assert float(line.value.split()[0]) < 1e-6
        assert line.value.endswith("(limit 1e-06)")


def test_one_line_per_field(lines: dict[str, tuple[CheckLine, ...]]) -> None:
    # Property: a bar has two lines (u, N), a beam four (w, phi, M, V).
    assert len(lines["bar-tip-force-bar"]) == 2
    assert len(lines["beam-simple-uniform-timoshenko"]) == 4


@pytest.mark.parametrize("key", _IDS)
def test_boundary_function_vanishes_on_the_exact_solution(key: str) -> None:
    # Property: the boundary rows built from the conditions hold exactly.
    case, solution = _PAIRS[_IDS.index(key)]
    system = build_system(case, solution.theory, REFERENCE)
    states = exact_states(system, solution, numbers(case, REFERENCE), span_grid(2))
    residual = system.bc(states[:, 0], states[:, -1])
    assert residual.shape == (states.shape[0],)
    assert np.max(np.abs(residual)) < 1e-6


def test_midspan_force_uses_two_spans() -> None:
    # Property: the point force splits the beam into two spans of 4 states.
    case = case_named("beam-simple-midspan-force")
    assert len(build_system(case, "euler-bernoulli", REFERENCE).spans) == 2


def test_a_wrong_solution_fails(log: Logger) -> None:
    # Property: scaling w by 1.001 shows up as a failing line.
    case = case_named("beam-simple-uniform")
    solution = solve_case(case, "euler-bernoulli", log=log)
    fields = dict(solution.fields)
    fields["w"] = fields["w"] * 1.001
    result = check_bvp(case, replace(solution, fields=fields), log=log)
    by_field = {line.detail.split(",")[0]: line for line in result}
    assert not by_field["w"].passed
    assert by_field["phi"].passed
