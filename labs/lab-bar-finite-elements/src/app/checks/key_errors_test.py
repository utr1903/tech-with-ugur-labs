"""Tests for the answer-key check."""

from __future__ import annotations

from dataclasses import replace

from app.cases import case_named
from app.checks.conftest import StudyOf
from app.checks.key_errors import check_key
from app.logging_setup import Logger
from app.numeric.poly import Poly
from app.study.converge import run_study


def test_key_check_passes_on_the_real_study(study_of: StudyOf) -> None:
    # Property: u_h and N_h lines hold for the ramp at both degrees.
    for order in (1, 2):
        results = check_key(study_of("bar-fixed-fixed-ramp", order))
        assert len(results) == 2
        assert all(r.passed for r in results)


def test_key_check_catches_shifted_load(log: Logger) -> None:
    # Property: a load 1% off the key's own weight fails both lines.
    case = case_named("bar-own-weight")
    shifted = replace(case, load=Poly((case.load.coefficients[0] * 1.01,)))
    results = check_key(run_study(shifted, 2, log=log))
    assert [r.passed for r in results] == [False, False]
