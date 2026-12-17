"""Checks every figure can be written: its text and maths all render."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from matplotlib.figure import Figure

from app.figures.cycle_draw import draw_key_cycle
from app.figures.examples import (
    BYTE_PAIR,
    CRIB,
    CYCLE_KEY,
    CYCLE_TEXT,
    OTP_MESSAGE,
    OTP_PAD,
    REUSE_M1,
    REUSE_M2,
    REUSE_PAD,
    crib_rows,
    cycle_rows,
    reuse_rows,
    xor_rows,
)
from app.figures.reuse_draw import draw_crib_drag, draw_pad_reuse
from app.figures.svg import write_svg
from app.figures.xor_draw import draw_pad_message, draw_xor_byte
from app.logging_setup import Logger


def _crib() -> Figure:
    r = reuse_rows(REUSE_M1, REUSE_M2, REUSE_PAD)
    return draw_crib_drag(r.c_xor, CRIB, crib_rows(r.c_xor, CRIB, REUSE_M2))


def _byte() -> Figure:
    return draw_xor_byte(xor_rows(*BYTE_PAIR))


def _pad() -> Figure:
    return draw_pad_message(xor_rows(OTP_MESSAGE, OTP_PAD))


def _reuse() -> Figure:
    return draw_pad_reuse(reuse_rows(REUSE_M1, REUSE_M2, REUSE_PAD))


def _cycle() -> Figure:
    return draw_key_cycle(cycle_rows(CYCLE_TEXT, CYCLE_KEY), len(CYCLE_KEY))


DRAWINGS: tuple[Callable[[], Figure], ...] = (_byte, _pad, _reuse, _crib, _cycle)


@pytest.mark.parametrize("draw", DRAWINGS)
def test_the_figure_writes_and_every_text_stays_inside(
    draw: Callable[[], Figure], tmp_path: Path, log: Logger
) -> None:
    # Property: the file is written (all maths parses) and no text runs off
    # any edge of the figure.
    figure = draw()
    write_svg(figure, tmp_path / "f.svg", log=log)
    figure.draw_without_rendering()
    width, height = figure.bbox.width, figure.bbox.height
    for text in figure.axes[0].texts:
        box = text.get_window_extent()
        assert box.x0 >= 0 and box.x1 <= width, text.get_text()
        assert box.y0 >= 0 and box.y1 <= height, text.get_text()
