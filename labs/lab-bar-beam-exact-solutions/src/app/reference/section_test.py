"""Tests for the reference section and the numbers of every case."""

from __future__ import annotations

import pytest

from app.cases.catalogue import CASES, case_named
from app.reference.section import POINT_LOAD, REFERENCE, SHORT, numbers
from app.symbols import ALPHA, EA, EA0, EI, KGA, Q0, L, P, Q


def test_reference_section_properties() -> None:
    # Property: the steel rectangle has L/h = 10 and the moduli of the README.
    assert REFERENCE.slenderness == 10
    assert REFERENCE.second_moment == pytest.approx(0.05 * 0.1**3 / 12)
    assert REFERENCE.shear_modulus == pytest.approx(210e9 / 2.6)
    assert REFERENCE.area == pytest.approx(0.005)
    assert REFERENCE.axial_stiffness == pytest.approx(210e9 * 0.005)


def test_short_beam_differs_only_in_length() -> None:
    # Property: the short beam has L/h = 2 and the same cross-section.
    assert SHORT.slenderness == 2
    assert SHORT.height == REFERENCE.height


def test_numbers_cover_the_stiffnesses_and_loads() -> None:
    # Property: every symbol a solution contains has an SI value.
    values = numbers(case_named("beam-cantilever-tip-force"))
    for symbol in (L, P, Q, Q0, ALPHA, EA, EA0, EI, KGA):
        assert symbol in values
    assert values[P] == POINT_LOAD
    assert values[EI] == pytest.approx(210e9 * 0.05 * 0.1**3 / 12)
    assert values[KGA] == pytest.approx(5 / 6 * 210e9 / 2.6 * 0.005)


def test_bar_own_weight_load_is_density_times_gravity_times_area() -> None:
    # Property: q of the hanging bar is rho g A, the beams' q is 10 kN/m.
    assert numbers(case_named("bar-own-weight"))[Q] == pytest.approx(
        7850 * 9.81 * 0.005
    )
    assert numbers(case_named("beam-cantilever-uniform"))[Q] == 10e3


def test_short_section_gives_the_short_length() -> None:
    # Property: numbers() reads the length from the section it is given.
    assert numbers(CASES[0], SHORT)[L] == 0.2
