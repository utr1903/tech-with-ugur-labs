"""Checks the figures do not depend on outside settings and keep their layout."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from matplotlib import rc_context
from matplotlib.figure import Figure
from matplotlib.text import Text

from app.figures.examples import (
    LCG_EXAMPLE,
    LCG_PLAINTEXT,
    LFSR_EXAMPLE,
    LFSR_PLAINTEXT,
    lcg_steps,
    lfsr_frames,
    xor_rows,
)
from app.figures.lcg_draw import draw_lcg_words
from app.figures.lfsr_draw import draw_lfsr_steps, draw_lfsr_xor
from app.figures.svg import write_svg
from app.generators.lcg import lcg_bytes
from app.generators.lfsr import lfsr_bytes
from app.logging_setup import Logger

# The least room, in cells, between any drawn shape and the figure's edge.
MARGIN = 0.2


def _lcg() -> Figure:
    rows = xor_rows(LCG_PLAINTEXT, lcg_bytes(LCG_EXAMPLE, 0, 8))
    return draw_lcg_words(LCG_EXAMPLE, lcg_steps(LCG_EXAMPLE, 2), rows)


def _steps() -> Figure:
    return draw_lfsr_steps(lfsr_frames(LFSR_EXAMPLE, 4))


def _xor() -> Figure:
    return draw_lfsr_xor(xor_rows(LFSR_PLAINTEXT, lfsr_bytes(LFSR_EXAMPLE, 0, 2)))


DRAWINGS: tuple[Callable[[], Figure], ...] = (_lcg, _steps, _xor)


@pytest.mark.parametrize("draw", DRAWINGS)
def test_outside_font_settings_do_not_change_the_file(
    draw: Callable[[], Figure], tmp_path: Path, log: Logger
) -> None:
    # Property: a different default font or maths font, as a matplotlibrc
    # would set, leaves the drawn bytes unchanged.
    write_svg(draw(), tmp_path / "plain" / "f.svg", log=log)
    with rc_context({"font.family": ["serif"], "mathtext.fontset": "cm"}):
        write_svg(draw(), tmp_path / "other" / "f.svg", log=log)
    plain = (tmp_path / "plain" / "f.svg").read_bytes()
    assert (tmp_path / "other" / "f.svg").read_bytes() == plain


@pytest.mark.parametrize("draw", DRAWINGS)
def test_every_shape_keeps_a_margin_from_the_edge(draw: Callable[[], Figure]) -> None:
    # Property: nothing touches the border of the white card.
    figure = draw()
    axis = figure.axes[0]
    (x0, x1), (y0, y1) = axis.get_xlim(), axis.get_ylim()
    for patch in axis.patches:
        box = patch.get_path().get_extents(patch.get_patch_transform())
        assert box.y0 >= y0 + MARGIN and box.y1 <= y1 - MARGIN
        assert box.x0 >= x0 and box.x1 <= x1


def _xy(figure: Figure, gid: str) -> tuple[float, float]:
    """Returns where the text with id `gid` is anchored, in cells."""
    for text in figure.findobj(Text):
        if text.get_gid() == gid:
            x, y = text.get_position()
            return float(x), float(y)
    raise AssertionError(f"no text {gid}")


def test_register_cells_run_left_to_right_and_taps_sit_under_their_cells() -> None:
    # Property: sigma_i is the leftmost cell, and each tau label is under
    # the cell it taps, not only named.
    figure = _steps()
    for f in lfsr_frames(LFSR_EXAMPLE, 4):
        xs = [_xy(figure, f"cell-{f.step}-{r}")[0] for r in range(4)]
        assert xs == sorted(xs)
        assert _xy(figure, f"out-{f.step}")[0] < xs[0]
        assert _xy(figure, f"new-{f.step}")[0] > xs[-1]
        for r in f.taps:
            assert xs[r] - 0.5 <= _xy(figure, f"tap-{f.step}-{r}")[0] <= xs[r] + 0.5


def test_bits_run_most_significant_first_and_rows_keep_their_order() -> None:
    # Property: bit 0 of a byte is left of bit 7, and both XOR figures put
    # the keystream on top, the message under it and the ciphertext last.
    xor_figure, lcg_figure = _xor(), _lcg()
    xs = [_xy(xor_figure, f"z-0-{b}")[0] for b in range(8)]
    assert xs == sorted(xs)
    heights = [_xy(xor_figure, f"{row}-0-0")[1] for row in ("z", "m", "c")]
    assert heights == sorted(heights, reverse=True)
    heights = [_xy(lcg_figure, gid)[1] for gid in ("word-0-0", "m-0", "c-0")]
    assert heights == sorted(heights, reverse=True)
