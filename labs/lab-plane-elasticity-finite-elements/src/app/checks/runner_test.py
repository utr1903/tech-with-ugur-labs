"""Tests for the runner of all checks."""

from __future__ import annotations

from app.checks.model import line_of
from app.checks.runner import run_checks
from app.logging_setup import Logger


def test_every_check_passes(log: Logger) -> None:
    # Property: all eight checks run and every line holds.
    results = run_checks(log=log)
    assert all(r.passed for r in results), [line_of(r) for r in results if not r.passed]
    assert list(dict.fromkeys(r.check for r in results)) == [
        "solver",
        "notations",
        "patch",
        "rates",
        "energy",
        "equilibrium",
        "locking",
        "link",
    ]
