"""Helpers the figure tests share: reading what a figure drew, by id."""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
import pytest
from matplotlib.colors import to_hex
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Patch
from matplotlib.path import Path
from matplotlib.text import Text
from matplotlib.transforms import Bbox

type Point = tuple[float, float]
type TextsById = Callable[[Figure], dict[str, str]]
type LayoutCheck = Callable[[Figure], None]

# The widest a figure may be, the smallest text, and the least room, in
# inches on the page, between any shape and the edge of its axes: 0.2
# drawing units of the 2-units-per-inch derivation figures.
MAX_WIDTH_INCHES = 8
MIN_FONT_POINTS = 10
MARGIN_INCHES = 0.1


def _texts(figure: Figure) -> dict[str, str]:
    """Returns every text that carries an id, keyed by that id."""
    found: dict[str, str] = {}
    for text in figure.findobj(Text):
        gid = text.get_gid()
        if gid:
            found[gid] = text.get_text()
    return found


@pytest.fixture
def texts_by_id() -> TextsById:
    """The texts of a figure by id, as the drawing tests read them."""
    return _texts


def _check_layout(figure: Figure) -> None:
    """Asserts the figure fits a column, stays legible and keeps its margins.

    Every shape and every line of every axis keeps MARGIN_INCHES from
    that axis's frame. It is measured on the page, so it holds alike for
    drawing units, inverted axes and log axes.
    """
    assert figure.get_figwidth() <= MAX_WIDTH_INCHES
    sizes = [float(t.get_fontsize()) for t in figure.findobj(Text) if t.get_text()]
    assert min(sizes) >= MIN_FONT_POINTS
    margin = MARGIN_INCHES * figure.dpi
    for axis in figure.axes:
        frame = axis.get_window_extent()
        boxes = [
            (p.get_gid(), p.get_path().get_extents(p.get_transform()))
            for p in axis.patches
        ]
        for line in axis.lines:
            xy = np.asarray(line.get_xydata(), dtype=float)
            boxes.append((line.get_gid(), Bbox.null()))
            boxes[-1][1].update_from_data_xy(
                line.get_transform().transform(xy), ignore=True
            )
        for gid, box in boxes:
            assert box.y0 >= frame.y0 + margin and box.y1 <= frame.y1 - margin, gid
            assert box.x0 >= frame.x0 + margin and box.x1 <= frame.x1 - margin, gid


@pytest.fixture
def check_layout() -> LayoutCheck:
    """Checks width, font sizes and edge margins of a figure."""
    return _check_layout


def text_position(figure: Figure, gid: str) -> Point:
    """Returns where the text with id `gid` is anchored, in drawing units."""
    for text in figure.findobj(Text):
        if text.get_gid() == gid:
            x, y = text.get_position()
            return float(x), float(y)
    raise AssertionError(f"no text {gid}")


def arrow_ends(figure: Figure, gid: str) -> tuple[Point, Point]:
    """Returns the tail and the tip of the arrow with id `gid`.

    The tail is where the arrow's path starts; the tip is the point of
    the path farthest from it, which is the head for any straight arrow
    and for any arc of less than half a turn. The head is drawn a line
    width short of the end point, so compare the tip with a tolerance.
    """
    for patch in figure.findobj(FancyArrowPatch):
        if patch.get_gid() == gid:
            path = patch.get_path()
            vertices = np.asarray(path.vertices, dtype=float).tolist()
            codes = np.asarray(path.codes).tolist()
            # A closed head ends in a placeholder vertex that is not drawn.
            points = [
                (float(x), float(y))
                for (x, y), code in zip(vertices, codes, strict=True)
                if code != Path.CLOSEPOLY
            ]
            tail = points[0]
            tip = max(points, key=lambda p: math.dist(p, tail))
            return tail, tip
    raise AssertionError(f"no arrow {gid}")


def turning(figure: Figure, gid: str, centre: Point) -> float:
    """Returns > 0 if the arrow `gid` turns counter-clockwise about `centre`.

    Counter-clockwise as seen on the page, x to the right and up the page.
    """
    (tx, ty), (hx, hy) = arrow_ends(figure, gid)
    cx, cy = centre
    return (tx - cx) * (hy - cy) - (ty - cy) * (hx - cx)


def line_points(figure: Figure, gid: str) -> list[Point]:
    """Returns the points of the line with id `gid`."""
    for line in figure.findobj(Line2D):
        if line.get_gid() == gid:
            xy = np.asarray(line.get_xydata(), dtype=float).tolist()
            return [(float(x), float(y)) for x, y in xy]
    raise AssertionError(f"no line {gid}")


def fill_of(figure: Figure, gid: str) -> str:
    """Returns the fill colour, as #rrggbb, of the patch with id `gid`."""
    for patch in figure.findobj(Patch):
        if patch.get_gid() == gid:
            return str(to_hex(patch.get_facecolor()))
    raise AssertionError(f"no patch {gid}")
