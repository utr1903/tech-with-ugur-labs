"""Tests for the runner of all checks."""

from __future__ import annotations

import pytest

from app.checks.conftest import StudyOf
from app.checks.model import line_of
from app.checks.runner import checks_at, run_checks
from app.errors import CheckError
from app.study.converge import studies


def test_every_check_passes_on_every_study() -> None:
    # Property: all eight studies pass all six checks, each check name present.
    results = run_checks(studies())
    assert all(r.passed for r in results), [line_of(r) for r in results if not r.passed]
    assert {r.check for r in results} == {
        "solver",
        "answer key",
        "rates",
        "exact nodes",
        "energy",
        "reactions",
    }
    assert {(r.case, r.order) for r in results} == {
        (s.case.name, s.order) for s in studies()
    }


def test_checks_at_one_mesh_state_that_mesh(study_of: StudyOf) -> None:
    # Property: per-mesh lines name 4 elements; ladder lines name 1…64.
    results = checks_at(study_of("bar-own-weight", 1), 4)
    by_check = {r.check: r.meshes for r in results}
    assert by_check["solver"] in ("4", "2")
    assert by_check["reactions"] == "4"
    assert by_check["answer key"] == "1…64"
    assert all(r.passed for r in results)


def test_checks_at_refuses_a_missing_mesh(study_of: StudyOf) -> None:
    # Property: a mesh outside the ladder is a named error, not a silent empty.
    with pytest.raises(CheckError):
        checks_at(study_of("bar-own-weight", 1), 5)


def test_a_line_states_computation_value_and_limit(study_of: StudyOf) -> None:
    # Property: the line carries what was computed, the value and the limit.
    results = run_checks([study_of("bar-fixed-fixed-ramp", 2)])
    text = line_of(next(r for r in results if r.check == "rates"))
    assert text == (
        "rates: bar-fixed-fixed-ramp, p=2, 1…64 elements: slope of the L2 error, "
        "32 → 64 elements = 3.000 (limit theory 3, ±0.05)"
    )
