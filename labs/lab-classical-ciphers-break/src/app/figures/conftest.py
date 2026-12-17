"""Helpers the figure tests share: reading what a figure wrote, by id."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from matplotlib.colors import to_rgba
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.text import Text

type TextsById = Callable[[Figure], dict[str, str]]
type FontSizes = Callable[[Figure], list[float]]
type LayoutCheck = Callable[[Figure], None]

# The widest a figure may be, the smallest text, and the least room, in
# cells, between any shape and the top or bottom edge.
MAX_WIDTH_INCHES = 8
MIN_FONT_POINTS = 10
MARGIN = 0.2


def _texts(figure: Figure) -> dict[str, str]:
    """Returns every text that carries an id, keyed by that id."""
    found: dict[str, str] = {}
    for text in figure.findobj(Text):
        gid = text.get_gid()
        if gid:
            found[gid] = text.get_text()
    return found


def _font_sizes(figure: Figure) -> list[float]:
    """Returns the size of every text the figure shows."""
    return [float(t.get_fontsize()) for t in figure.findobj(Text) if t.get_text()]


@pytest.fixture
def texts_by_id() -> TextsById:
    """The texts of a figure by id, as the drawing tests read them."""
    return _texts


@pytest.fixture
def font_sizes() -> FontSizes:
    """The font sizes of a figure's texts."""
    return _font_sizes


def _check_layout(figure: Figure) -> None:
    """Asserts the figure fits a column, stays legible and keeps its margins."""
    assert figure.get_figwidth() <= MAX_WIDTH_INCHES
    assert min(_font_sizes(figure)) >= MIN_FONT_POINTS
    axis = figure.axes[0]
    (x0, x1), (y0, y1) = axis.get_xlim(), axis.get_ylim()
    for patch in axis.patches:
        box = patch.get_path().get_extents(patch.get_patch_transform())
        assert box.y0 >= y0 + MARGIN and box.y1 <= y1 - MARGIN
        assert box.x0 >= x0 and box.x1 <= x1


@pytest.fixture
def check_layout() -> LayoutCheck:
    """Checks width, font sizes and edge margins of a figure."""
    return _check_layout


def text_position(figure: Figure, gid: str) -> tuple[float, float]:
    """Returns where the text with id `gid` is anchored, in cells."""
    for text in figure.findobj(Text):
        if text.get_gid() == gid:
            x, y = text.get_position()
            return float(x), float(y)
    raise AssertionError(f"no text {gid}")


def fill_of(figure: Figure, gid: str) -> tuple[float, float, float, float] | None:
    """Returns the tint of the cell with id `gid`, or None if it is white."""
    for patch in figure.findobj(Patch):
        if patch.get_gid() == f"{gid}-box":
            colour = to_rgba(patch.get_facecolor())
            return None if colour == (1.0, 1.0, 1.0, 1.0) else colour
    raise AssertionError(f"no cell {gid}")
