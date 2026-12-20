"""Tests for the convergence study."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from app.cases import CASE_NAMES, case_named
from app.logging_setup import Logger
from app.numeric.energy import exact_energy
from app.numeric.norms import relative_errors
from app.numeric.solve import solve_case
from app.study.converge import MESH_SEQUENCE, Study, run_study, slope, studies


def _study(name: str, order: int) -> Study:
    """The shared study of one case at one order."""
    for study in studies():
        if study.case.name == name and study.order == order:
            return study
    raise AssertionError((name, order))


def _slopes(study: Study) -> tuple[float, float]:
    """The 32 -> 64 slopes of the L2 and the energy error."""
    coarse, fine = study.results[-2].errors, study.results[-1].errors
    return slope(coarse.l2, fine.l2), slope(coarse.energy, fine.energy)


@pytest.mark.parametrize(
    ("name", "order", "l2", "energy"),
    [
        ("bar-own-weight", 1, 2.0, 1.0),
        ("bar-fixed-fixed-ramp", 1, 2.0, 1.0),
        ("bar-fixed-fixed-ramp", 2, 3.0, 2.0),
        ("bar-taper-tip-force", 1, 2.0, 1.0),
        ("bar-taper-tip-force", 2, 3.0, 2.0),
    ],
)
def test_slopes_match_theory(name: str, order: int, l2: float, energy: float) -> None:
    # Property: the 32 -> 64 slopes are p + 1 (L2) and p (energy) to +-0.01.
    found_l2, found_energy = _slopes(_study(name, order))
    assert found_l2 == pytest.approx(l2, abs=0.01)
    assert found_energy == pytest.approx(energy, abs=0.01)


def test_studies_come_in_lecture_order() -> None:
    # Property: 8 studies, cases in CASES order, order 1 before order 2.
    found = [(s.case.name, s.order) for s in studies()]
    assert found == [(name, p) for name in CASE_NAMES for p in (1, 2)]
    assert studies() is studies()
    assert all(tuple(r.elements for r in s.results) == MESH_SEQUENCE for s in studies())


def test_contained_cases_at_rounding() -> None:
    # Property: where u lies in the element space, every error is <= 1e-12.
    contained = [s for s in studies() if s.contained]
    assert [(s.case.name, s.order) for s in contained] == [
        ("bar-tip-force", 1),
        ("bar-tip-force", 2),
        ("bar-own-weight", 2),
    ]
    for study in contained:
        for result in study.results:
            assert result.errors.l2 <= 1e-12
            assert result.errors.energy <= 1e-12
            assert result.errors.nodal <= 1e-12


def test_energy_below_exact_and_rising() -> None:
    # Property: U_h <= U(1 + 1e-12) and U_h rises when the mesh is refined.
    for study in studies():
        exact = exact_energy(study.case)
        energies = [r.strain_energy for r in study.results]
        for found in energies:
            assert found <= exact * (1 + 1e-12)
        for coarse, fine in zip(energies, energies[1:], strict=False):
            assert fine >= coarse * (1 - 1e-12) - 1e-30


def test_contained_energy_equals_the_exact_energy() -> None:
    # Property: where u is in the element space, U_h = U to 1e-10 on every mesh.
    contained = [s for s in studies() if s.contained]
    assert len(contained) == 3
    for study in contained:
        exact = exact_energy(study.case)
        for result in study.results:
            assert result.strain_energy == pytest.approx(exact, rel=1e-10)


def test_own_weight_energy_is_the_closed_form() -> None:
    # Property: for own weight U = q^2 L^3 / (6 EA), pinned to 1e-12.
    case = case_named("bar-own-weight")
    q = case.load.coefficients[0]
    ea = case.stiffness.coefficients[0]
    assert exact_energy(case) == pytest.approx(
        q**2 * case.length**3 / (6 * ea), rel=1e-12
    )


def test_zero_unknown_mesh_counts(log: Logger) -> None:
    # Property: ramp, 1 linear element: l2 == 1.0, energy == 1.0, U_h == 0.
    study = run_study(case_named("bar-fixed-fixed-ramp"), 1, log=log)
    first = study.results[0]
    assert first.elements == 1
    assert first.errors.l2 == 1.0
    assert first.errors.energy == 1.0
    assert first.strain_energy == 0.0


def test_norm_detects_a_perturbed_solution(log: Logger) -> None:
    # Property: moving one nodal value by 1% of the largest u raises every norm.
    case = case_named("bar-own-weight")
    solution = solve_case(case, elements=8, order=2, log=log)
    before = relative_errors(solution)
    d = solution.displacements.copy()
    d[4] += 0.01 * float(max(abs(d)))
    after = relative_errors(replace(solution, displacements=d))
    assert before.l2 < 1e-12
    assert after.l2 > 1e-4
    assert after.energy > 1e-3
    assert after.nodal > 1e-3


def test_slope_is_a_base_two_logarithm() -> None:
    # Property: halving the error is one unit of slope.
    assert slope(1.0, 0.5) == pytest.approx(1.0)
    assert slope(8.0, 1.0) == pytest.approx(math.log2(8.0))
