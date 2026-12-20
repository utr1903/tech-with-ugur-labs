"""Tests for the energy check."""

from __future__ import annotations

from dataclasses import replace

from app.checks.conftest import Corrupt, StudyOf
from app.checks.energy import check_energy
from app.numeric.energy import exact_energy
from app.study.converge import MeshResult, Study


def test_energy_check_passes_on_the_real_study(study_of: StudyOf) -> None:
    # Property: both energy lines hold for every case at both degrees.
    for name in ("bar-tip-force", "bar-own-weight", "bar-fixed-fixed-ramp"):
        for order in (1, 2):
            study = study_of(name, order)
            results = check_energy(study, exact_energy(study.case))
            assert len(results) == 2
            assert all(r.passed for r in results)


def test_energy_check_catches_energy_above_exact(
    study_of: StudyOf, corrupt: Corrupt
) -> None:
    # Property: U_h raised 1e-3 above U fails the bound.
    study = study_of("bar-taper-tip-force", 2)
    exact = exact_energy(study.case)

    def above(result: MeshResult) -> MeshResult:
        return replace(result, strain_energy=exact * (1 + 1e-3))

    results = check_energy(corrupt(study, above), exact)
    assert not results[0].passed


def test_energy_check_catches_an_energy_that_falls(study_of: StudyOf) -> None:
    # Property: U_h dropping from one mesh to the next fails the nesting line.
    study = study_of("bar-taper-tip-force", 2)
    exact = exact_energy(study.case)
    results = tuple(
        replace(r, strain_energy=exact * (0.9 - 0.01 * i))
        for i, r in enumerate(study.results)
    )
    found = check_energy(replace(study, results=results), exact)
    assert found[0].passed
    assert not found[1].passed


def test_energy_check_on_one_mesh_has_no_nesting_line(study_of: StudyOf) -> None:
    # Property: a single mesh gives the bound alone.
    study = study_of("bar-own-weight", 1)
    single = Study(
        case=study.case, order=1, results=study.results[3:4], contained=False
    )
    assert len(check_energy(single, exact_energy(study.case))) == 1
