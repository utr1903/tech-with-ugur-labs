"""Tests for the comparison of V and M in the two theories."""

from __future__ import annotations

import pytest
from structlog.testing import capture_logs

from app.cases.catalogue import CASES, case_named
from app.compare import forces
from app.compare.forces import forces_agree
from app.errors import CheckError
from app.logging_setup import Logger, get_logger

_BEAMS = [case.name for case in CASES if case.structure == "beam"]


@pytest.mark.parametrize("name", _BEAMS[:5])
def test_statically_determinate_and_symmetric_cases_agree(
    log: Logger, name: str
) -> None:
    # Property: V and M are the same expressions in both theories.
    assert forces_agree(case_named(name), log=log)


def test_the_propped_beam_differs(log: Logger) -> None:
    # Property: the statically indeterminate propped beam has different V and M.
    assert not forces_agree(case_named("beam-propped-uniform"), log=log)


def _broken(*_args: object, **_kwargs: object) -> None:
    """Stands in for a solver that fails for a reason the lab did not foresee."""
    raise ZeroDivisionError("boom")


def test_a_failure_is_logged_once_and_raised_as_a_check_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: an unforeseen failure gives one error line and a CheckError.
    monkeypatch.setattr(forces, "solve_case", _broken)
    with capture_logs() as logs, pytest.raises(CheckError, match="boom"):
        forces_agree(case_named("beam-simple-uniform"), log=get_logger())
    failed = [entry for entry in logs if entry["log_level"] == "error"]
    assert [entry["event"] for entry in failed] == ["Comparing V and M failed."]
