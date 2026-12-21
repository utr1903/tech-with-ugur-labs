"""Tests for the rates check."""

from __future__ import annotations

from dataclasses import replace

from app.checks.rates import check_rates
from app.study.rates import MeshResult, Study, largest_diameter, rate_studies


def test_rates_check_passes_on_both_elements() -> None:
    # Property: last slopes within 0.2 of 2 (L2) and 1 (energy), distance falling.
    for study in rate_studies():
        results = check_rates(study)
        assert [r.passed for r in results] == [True, True]
        assert "falls at every refinement" in results[0].computed


def _scaled(study: Study, power: float) -> Study:
    """The study with every error multiplied by l_max ** power."""

    def scale(result: MeshResult) -> MeshResult:
        factor = largest_diameter(study.case, result.mesh) ** power
        errors = replace(
            result.errors,
            l2=result.errors.l2 * factor,
            energy=result.errors.energy * factor,
        )
        return replace(result, errors=errors)

    return replace(study, results=tuple(scale(r) for r in study.results))


def test_rates_check_catches_wrong_slope() -> None:
    # Property: errors scaled by l^-0.5 give slopes near 1.5 / 0.5 and fail.
    study = _scaled(rate_studies()[0], -0.5)
    results = check_rates(study)
    assert [round(r.value, 1) for r in results] == [1.5, 0.5]
    assert [r.passed for r in results] == [False, False]


def test_rates_check_catches_a_distance_that_grows() -> None:
    # Property: a last slope inside 0.2 still fails when an earlier pair is
    # farther from the theory than the pair before it.
    study = rate_studies()[0]
    second = study.results[1]
    bumped = replace(
        second,
        errors=replace(
            second.errors,
            l2=second.errors.l2 * 0.75,
            energy=second.errors.energy * 0.75,
        ),
    )
    results = check_rates(
        replace(study, results=(study.results[0], bumped, *study.results[2:]))
    )
    assert all(abs(r.value - t) <= 0.2 for r, t in zip(results, (2, 1), strict=True))
    assert [r.passed for r in results] == [False, False]
