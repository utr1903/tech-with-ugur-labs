"""Tests for the rates check."""

from __future__ import annotations

from dataclasses import replace

import pytest

from app.checks.conftest import Corrupt, StudyOf
from app.checks.rates import check_rates
from app.errors import CheckError
from app.study.converge import MeshResult, Study


def test_rates_check_passes_on_the_real_study(study_of: StudyOf) -> None:
    # Property: taper slopes are within 0.05 of theory; contained cases at rounding.
    for order in (1, 2):
        assert all(
            r.passed for r in check_rates(study_of("bar-taper-tip-force", order))
        )
        assert all(r.passed for r in check_rates(study_of("bar-tip-force", order)))
    slopes = check_rates(study_of("bar-fixed-fixed-ramp", 2))
    assert [round(r.value, 2) for r in slopes] == [3.0, 2.0]
    assert slopes[0].computed == "slope of the L2 error, 32 → 64 elements"


def test_rates_check_catches_wrong_slope(study_of: StudyOf, corrupt: Corrupt) -> None:
    # Property: errors scaled by n^-0.5 shift both slopes by 0.5 and fail.
    def scale(result: MeshResult) -> MeshResult:
        factor = result.elements**-0.5
        errors = replace(
            result.errors,
            l2=result.errors.l2 * factor,
            energy=result.errors.energy * factor,
        )
        return replace(result, errors=errors)

    study = corrupt(study_of("bar-taper-tip-force", 2), scale)
    assert [r.passed for r in check_rates(study)] == [False, False]


def test_rates_check_catches_a_contained_case_with_error(
    study_of: StudyOf, corrupt: Corrupt
) -> None:
    # Property: a contained study with 1e-6 error is not at rounding.
    def spoil(result: MeshResult) -> MeshResult:
        return replace(result, errors=replace(result.errors, l2=1e-6))

    study = corrupt(study_of("bar-tip-force", 1), spoil)
    assert not check_rates(study)[0].passed


def test_a_slope_needs_two_meshes(study_of: StudyOf) -> None:
    # Property: one mesh of a non-contained study cannot give a slope.
    study = study_of("bar-taper-tip-force", 1)
    single = Study(
        case=study.case,
        order=1,
        results=study.results[:1],
        contained=False,
    )
    with pytest.raises(CheckError):
        check_rates(single)
