"""Tests for the energy check."""

from __future__ import annotations

from dataclasses import replace

from app.checks.conftest import SolutionOf
from app.checks.energy import check_energy
from app.study.rates import MeshResult, moment_studies, rate_studies


def test_energy_check_passes_on_studies_and_the_patch(
    solution_of: SolutionOf,
) -> None:
    # Property: U_h below U and rising on both ladders; the patch U_h equals U.
    for study in (*rate_studies(), *moment_studies()):
        assert [r.passed for r in check_energy(study)] == [True, True]
    for element in ("q4", "t3"):
        (patch,) = check_energy(solution_of("patch", element))
        assert patch.passed
        assert patch.computed == "|U_h - U| / U"
        (bound,) = check_energy(solution_of("cantilever-end-shear", element))
        assert bound.passed


def test_energy_check_catches_energy_above_exact() -> None:
    # Property: a U_h 1 % above U fails the bound line.
    def above(result: MeshResult) -> MeshResult:
        return replace(result, strain_energy=result.exact_energy * 1.01)

    study = rate_studies()[0]
    spoilt = replace(study, results=tuple(above(r) for r in study.results))
    assert not check_energy(spoilt)[0].passed


def test_energy_check_catches_energy_that_falls() -> None:
    # Property: a finer mesh with less energy than the coarser one fails "rising".
    study = moment_studies()[1]
    reversed_ = replace(study, results=tuple(reversed(study.results)))
    assert not check_energy(reversed_)[1].passed
