"""Figures: the member and its supports, as a structure is drawn.

Used by every load case of the lecture. A pin is a triangle, a roller a
triangle on the line it rolls on, a clamp a hatched wall; a free end
draws nothing. The loads are drawn by `app.figures.loads`.
"""

from __future__ import annotations

from matplotlib.axes import Axes
from matplotlib.patches import Polygon, Rectangle

from app.errors import FigureError
from app.figures.parts import INK

# Sizes of the support symbols, in drawing units.
_TRIANGLE = 0.45
_WALL_WIDE = 0.25
_WALL_HIGH = 1.4
_HATCHES = 6


def member(
    axis: Axes, x0: float, x1: float, y: float, *, depth: float, prefix: str = ""
) -> None:
    """Draws the member from x0 to x1 as a band of `depth` centred on y.

    Every id this module writes starts with `prefix`, so a figure with
    several members, supports or loads can tell them apart.
    """
    axis.add_patch(
        Rectangle(
            (x0, y - depth / 2),
            x1 - x0,
            depth,
            facecolor="white",
            edgecolor=INK,
            linewidth=1.4,
            gid=f"{prefix}member",
        )
    )


def _wall(axis: Axes, x: float, y: float, side: str, prefix: str) -> None:
    """Draws a hatched wall touching x, on `side` of it, centred on y."""
    left = x - _WALL_WIDE if side == "left" else x
    bottom = y - _WALL_HIGH / 2
    axis.add_patch(
        Rectangle(
            (left, bottom),
            _WALL_WIDE,
            _WALL_HIGH,
            facecolor="white",
            edgecolor=INK,
            linewidth=1.2,
            gid=f"{prefix}wall",
        )
    )
    # Hatching drawn as lines, not a fill pattern, so the bytes never vary.
    rise = _WALL_HIGH / _HATCHES
    for i in range(_HATCHES):
        y0 = bottom + i * rise
        axis.plot([left, left + _WALL_WIDE], [y0, y0 + rise], color=INK, lw=0.8)


def _triangle(axis: Axes, x: float, y: float, prefix: str) -> None:
    """Draws a support triangle with its tip at (x, y)."""
    corners = [
        (x, y),
        (x - _TRIANGLE / 2, y - _TRIANGLE),
        (x + _TRIANGLE / 2, y - _TRIANGLE),
    ]
    axis.add_patch(
        Polygon(
            corners,
            closed=True,
            facecolor="white",
            edgecolor=INK,
            gid=f"{prefix}support",
        )
    )


def support(
    axis: Axes,
    kind: str,
    x: float,
    y: float,
    *,
    side: str,
    depth: float = 0.0,
    prefix: str = "",
) -> None:
    """Draws the support `kind` at the end x of a member whose axis is at y.

    A wall is centred on the axis and stands on `side` of x. A pin or a
    roller hangs below the member: its tip touches the underside at
    y - depth / 2, so it never paints over the member's lower edge
    (depth 0 puts the tip on the axis itself).
    """
    if kind in ("fixed", "clamped"):
        _wall(axis, x, y, side, prefix)
    elif kind in ("pinned", "roller"):
        underside = y - depth / 2
        _triangle(axis, x, underside, prefix)
        if kind == "roller":
            base = underside - _TRIANGLE - 0.1
            axis.plot(
                [x - _TRIANGLE, x + _TRIANGLE],
                [base, base],
                color=INK,
                lw=1.2,
                gid=f"{prefix}roller-line",
            )
    elif kind != "free":
        raise FigureError(f"unknown support {kind!r}")
