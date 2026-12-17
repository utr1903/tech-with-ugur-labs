"""Checks the short-key figure draws the lab's own cycled key."""

from __future__ import annotations

from app.figures.conftest import LayoutCheck, TextsById, text_position
from app.figures.cycle_draw import draw_key_cycle
from app.figures.examples import CYCLE_KEY, CYCLE_TEXT, cycle_rows


def test_every_cell_and_key_position_is_drawn(texts_by_id: TextsById) -> None:
    # Property: k, m and c byte for byte, and k_(i mod 3) over each key cell.
    r = cycle_rows(CYCLE_TEXT, CYCLE_KEY)
    found = texts_by_id(draw_key_cycle(r, len(CYCLE_KEY)))
    named = (("k", r.keystream), ("m", r.plaintext), ("c", r.ciphertext))
    for name, data in named:
        assert [found[f"{name}-{i}"] for i in range(len(data))] == [
            f"{x:02x}" for x in data
        ]
    assert [found[f"pos-{i}"] for i in range(len(CYCLE_TEXT))] == [
        f"$k_{p}$" for p in r.positions
    ]


def test_rows_and_periods_are_in_order(texts_by_id: TextsById) -> None:
    # Property: key on top, message, result; a bracket per period of L bytes.
    r = cycle_rows(CYCLE_TEXT, CYCLE_KEY)
    figure = draw_key_cycle(r, len(CYCLE_KEY))
    heights = [text_position(figure, f"{n}-0")[1] for n in "kmc"]
    assert heights == sorted(heights, reverse=True)
    periods = [k for k in texts_by_id(figure) if k.startswith("period-")]
    assert len(periods) == -(-len(CYCLE_TEXT) // len(CYCLE_KEY))


def test_the_cycle_figure_fits_and_keeps_margins(check_layout: LayoutCheck) -> None:
    # Property: a blog column, 10 points or more, nothing on the edge.
    check_layout(draw_key_cycle(cycle_rows(CYCLE_TEXT, CYCLE_KEY), len(CYCLE_KEY)))
