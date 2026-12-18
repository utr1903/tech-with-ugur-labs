"""Tests for the solve_bvp check: every solution agrees with the solver."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest
from structlog.testing import capture_logs

from app.cases.catalogue import all_solutions, case_named, solve_case
from app.cases.model import Case
from app.checks import bvp
from app.checks.bvp import check_bvp, exact_states
from app.checks.bvp_systems import System, Vec, build_system, span_grid
from app.checks.model import CheckLine
from app.errors import CheckError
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
        assert line.detail.endswith("over 201 points per span")


def test_one_line_per_field(lines: dict[str, tuple[CheckLine, ...]]) -> None:
    # Property: a bar has two lines (u, N), a beam four (w, phi, M, V).
    assert len(lines["bar-tip-force-bar"]) == 2
    assert len(lines["beam-simple-uniform-timoshenko"]) == 4


def _row_tolerance(system: System, states: Vec) -> Vec:
    """1e-9 of the size of the fields (and the value) each boundary row touches."""
    scale = np.max(np.abs(states), axis=1)
    zero = np.zeros(states.shape[0])
    base = system.bc(zero, zero)
    tolerance = 1e-9 * np.abs(base)
    for k in range(states.shape[0]):
        probe = zero.copy()
        probe[k] = 1.0
        touched = (system.bc(probe, zero) != base) | (system.bc(zero, probe) != base)
        tolerance = np.where(touched, np.maximum(tolerance, 1e-9 * scale[k]), tolerance)
    result: Vec = tolerance
    return result


@pytest.mark.parametrize("key", _IDS)
def test_boundary_function_vanishes_on_the_exact_solution(key: str) -> None:
    # Property: every boundary row is zero to 1e-9 of the size of what it compares.
    case, solution = _PAIRS[_IDS.index(key)]
    system = build_system(case, solution.theory, REFERENCE)
    values = numbers(case, REFERENCE)
    ends = exact_states(system, solution, values, span_grid(2))
    residual = system.bc(ends[:, 0], ends[:, -1])
    assert residual.shape == (ends.shape[0],)
    # the size of each field comes from the whole span, not from its two ends
    whole = exact_states(system, solution, values, span_grid(41))
    assert np.all(np.abs(residual) <= _row_tolerance(system, whole))


@pytest.mark.parametrize(
    "name",
    ["beam-simple-midspan-force", "beam-simple-uniform", "beam-cantilever-tip-force"],
)
def test_a_wrong_system_fails(name: str, log: Logger) -> None:
    # Property: flipping the sign of the load (the point-force jump, q, or the
    # tip force) makes solve_bvp disagree with the correct solution.
    case = case_named(name)
    solution = solve_case(case, "euler-bernoulli", log=log)
    conditions = tuple(
        replace(c, value=-c.value) if c.field == "V" else c for c in case.conditions
    )
    wrong = replace(case, load=-case.load, conditions=conditions)
    assert not all(line.passed for line in check_bvp(wrong, solution, log=log))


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


def _broken(*_args: object, **_kwargs: object) -> None:
    """Stands in for a solver that fails for a reason the lab did not foresee."""
    raise ValueError("boom")


def test_a_solver_failure_is_logged_once_and_raised_as_a_check_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: a failure inside solve_bvp gives one error line and a CheckError.
    case, solution = _PAIRS[0]
    monkeypatch.setattr(bvp, "solve_bvp", _broken)
    with capture_logs() as logs, pytest.raises(CheckError, match="boom"):
        check_bvp(case, solution, log=get_logger())
    failed = [entry for entry in logs if entry["log_level"] == "error"]
    assert [entry["event"] for entry in failed] == ["Running solve_bvp failed."]
