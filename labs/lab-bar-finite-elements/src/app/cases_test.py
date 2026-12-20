"""Checks for the four cases, the reference numbers and the key."""

from __future__ import annotations

import pytest

from app import reference
from app.cases import CASE_NAMES, CASES, case_named
from app.errors import CaseError
from app.key import exact_n, exact_u
from app.numeric.poly import evaluate


def test_cases_match_part_1_numbers() -> None:
    # Property: q = 385.04 (2 dp), EA = 1.05e9, and the tip-force key has u(L) = PL/EA.
    assert round(reference.OWN_WEIGHT, 2) == 385.04
    assert pytest.approx(1.05e9) == reference.AXIAL_STIFFNESS
    case = CASES["bar-tip-force"]
    assert exact_u(case)(case.length) == pytest.approx(
        reference.POINT_LOAD * case.length / 1.05e9
    )


def test_case_order_is_the_lecture_order() -> None:
    # Property: the cases come in the order of the lecture.
    assert CASE_NAMES == (
        "bar-tip-force",
        "bar-own-weight",
        "bar-fixed-fixed-ramp",
        "bar-taper-tip-force",
    )


def test_unknown_case_lists_names() -> None:
    # Property: the error for an unknown case names every valid case.
    with pytest.raises(CaseError) as raised:
        case_named("bar-x")
    for name in CASE_NAMES:
        assert name in str(raised.value)


def test_taper_stiffness_halves_at_the_tip() -> None:
    # Property: EA(L) = (1 - alpha) EA_0 for the taper.
    case = CASES["bar-taper-tip-force"]
    assert evaluate(case.stiffness, case.length) == pytest.approx(0.5 * 1.05e9)


@pytest.mark.parametrize("name", CASE_NAMES)
def test_key_reads_every_case(name: str) -> None:
    # Property: u(0) = 0 and N is finite; N(L) = P for tip-force cases.
    case = case_named(name)
    assert exact_u(case)(0.0) == pytest.approx(0.0, abs=1e-18)
    if case.end_force:
        assert exact_n(case)(case.length) == pytest.approx(case.end_force)
