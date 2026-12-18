"""Checks for the curves the figures plot, sampled from the answer key."""

from __future__ import annotations

import math

import pytest

from app.errors import FigureError
from app.figures.curves import (
    Curve,
    magnification,
    quantity,
    sample,
    significant,
    spots,
)
from app.reference.section import POINT_LOAD, REFERENCE

_EI = REFERENCE.bending_stiffness


def test_the_cantilever_tip_deflection_is_p_l_cubed_over_3_ei() -> None:
    # Property: w(L) of the tip-loaded cantilever is P L^3 / 3EI.
    curve = sample("beam-cantilever-tip-force", "euler-bernoulli", "w")
    assert curve.xs[0] == 0 and curve.xs[-1] == REFERENCE.length
    assert curve.ys[-1] == pytest.approx(
        POINT_LOAD * REFERENCE.length**3 / (3 * _EI), rel=1e-9
    )
    assert curve.ys[-1] == pytest.approx(3.810e-3, rel=1e-3)


def test_the_simple_beam_midspan_deflection_is_5_q_l4_over_384_ei() -> None:
    # Property: w(L/2) = 5 q L^4 / 384 EI, and 101 points put L/2 on the grid.
    curve = sample("beam-simple-uniform", "euler-bernoulli", "w")
    assert len(curve.xs) == 101 and curve.xs[50] == pytest.approx(0.5)
    assert curve.ys[50] == pytest.approx(5 * 10e3 / (384 * _EI), rel=1e-9)


def test_values_are_rounded_to_nine_significant_digits() -> None:
    # Property: every sampled value prints back unchanged at 9 digits.
    assert significant(1.23456789123) == 1.23456789
    assert significant(-0.000123456789123) == -0.000123456789
    curve = sample("bar-taper-tip-force", "bar", "u")
    assert all(float(f"{y:.9g}") == y for y in curve.ys)


def test_an_unknown_solution_fails_with_a_figure_error() -> None:
    # Property: a case, theory or field the key lacks is named in the error.
    with pytest.raises(FigureError, match="bar-tip-force"):
        sample("bar-tip-force", "timoshenko", "w")
    with pytest.raises(FigureError, match="'w'"):
        sample("bar-tip-force", "bar", "w")


@pytest.mark.parametrize(
    ("largest", "expected"),
    [(3.81e-3, 20.0), (1.5e-4, 500.0), (0.125, 1.0), (1e-3, 100.0), (2e-4, 500.0)],
)
def test_magnification_is_the_largest_1_2_5_number_that_fits(
    largest: float, expected: float
) -> None:
    # Property: N is 1, 2 or 5 times a power of ten, N * largest <= span/8,
    # and the next 1-2-5 number would overshoot span/8.
    curves = [Curve(xs=(0.0, 1.0), ys=(0.0, largest)), Curve(xs=(0.0,), ys=(-0.0,))]
    factor = magnification(curves, 1.0)
    assert factor == expected
    mantissa = factor / 10 ** math.floor(math.log10(factor))
    assert round(mantissa, 9) in (1, 2, 5)
    following = factor * (2.5 if round(mantissa, 9) == 2 else 2)
    assert factor * largest <= 1 / 8 < following * largest


def test_magnification_of_nothing_fails() -> None:
    # Property: a curve that is zero everywhere cannot be magnified.
    with pytest.raises(FigureError):
        magnification([Curve(xs=(0.0, 1.0), ys=(0.0, 0.0))], 1.0)


def test_a_quantity_has_three_significant_digits_and_a_true_minus() -> None:
    # Property: fixed formatting, a real minus sign and the unit.
    assert quantity(-5000.0, 1e-3, "kN") == "−5 kN"
    assert quantity(1250.0, 1e-3, "kNm") == "1.25 kNm"
    assert quantity(0.003810, 1e3, "mm") == "3.81 mm"


def test_spots_are_the_nonzero_ends_and_the_interior_extremes() -> None:
    # Property: zero ends are skipped, interior peaks are found (also a
    # peak split over two equal samples), and either side of a jump is not.
    hump = Curve(xs=(0, 1, 2, 3, 4), ys=(0.0, 1.0, 2.0, 1.0, -1.0))
    assert spots(hump) == (("peak", 2), ("end", 4))
    step = Curve(xs=(0, 1, 2, 3), ys=(5.0, 5.0, -5.0, -5.0))
    assert spots(step) == (("start", 0), ("end", 3))
    # The true peak between two samples gives two equal values.
    pair = Curve(xs=(0, 1, 2, 3, 4), ys=(-1.0, 0.5, 0.7, 0.7, 0.0))
    assert spots(pair) == (("start", 0), ("peak", 2))
