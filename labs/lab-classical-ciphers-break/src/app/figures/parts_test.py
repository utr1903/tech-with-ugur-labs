"""Checks for the pieces the figures are built from."""

from __future__ import annotations

from matplotlib.colors import to_rgba

from app.figures.conftest import fill_of
from app.figures.parts import BLUE, KEY_COLOURS, TINT, canvas, cell


def test_a_tinted_cell_reports_its_tint_and_a_plain_one_none() -> None:
    # Property: a test can read which cells are shaded, and in what colour.
    figure, axis = canvas(2, 4, 2)
    cell(axis, 0.5, 0.5, "A", "a", colour=BLUE)
    cell(axis, 2.5, 0.5, "B", "b")
    assert fill_of(figure, "a") == to_rgba(BLUE, TINT)
    assert fill_of(figure, "b") is None


def test_five_key_positions_get_five_different_colours() -> None:
    # Property: a key of length 5 never shares a tint between positions.
    assert len(set(KEY_COLOURS)) == 5
