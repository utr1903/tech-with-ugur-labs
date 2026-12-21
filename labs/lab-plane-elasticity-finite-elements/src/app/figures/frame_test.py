"""Checks for the frame that maps a graph's own units onto the page."""

from __future__ import annotations

import pytest

from app.figures.conftest import line_points
from app.figures.frame import Frame, curve, padded, tidy
from app.figures.parts import canvas


def test_a_frame_maps_its_corners_to_the_page() -> None:
    # Property: the frame's range ends land on its page edges.
    frame = Frame(1.0, 2.0, 4.0, 3.0, (0.0, 2.0), (-1.0, 1.0))
    assert (frame.px(0.0), frame.px(2.0)) == (1.0, 5.0)
    assert (frame.py(-1.0), frame.py(1.0)) == (2.0, 5.0)


def test_a_curve_is_drawn_in_page_units() -> None:
    # Property: the points of a curve are the mapped data, in order.
    frame = Frame(1.0, 2.0, 4.0, 3.0, (0.0, 2.0), (-1.0, 1.0))
    figure, axis = canvas(6, 12, 8)
    curve(axis, frame, [0.0, 1.0, 2.0], [-1.0, 0.0, 1.0], gid="c")
    assert line_points(figure, "c") == pytest.approx([(1, 2), (3, 3.5), (5, 5)])


def test_tidy_removes_the_last_bits_and_negative_zero() -> None:
    # Property: values differing in the last bit become the same number,
    # and -0.0 is written as 0.0, so the bytes of a figure cannot differ.
    assert tidy([0.1 + 0.2]) == tidy([0.3])
    assert str(tidy([-1e-12])[0]) == "0.0"


def test_padded_always_contains_zero_and_the_data() -> None:
    # Property: the range holds 0, every value and some room around them.
    low, high = padded([0.2, 0.8])
    assert low < 0.0 < 0.8 < high
