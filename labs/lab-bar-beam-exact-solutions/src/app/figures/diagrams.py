"""Figures: a quantity along the member drawn as a diagram over a zero line.

Used by the internal-force and deformation panels of every load case.
A diagram is drawn on the page's x scale, so it lines up with the
member above it; its values are written beside it in the shown unit,
so no tick marks are needed. Whether positive values go up or down
the page is the caller's choice, and the panel's heading says which.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from matplotlib.axes import Axes

from app.figures.curves import Curve, quantity, spots
from app.figures.layout import LEFT, RIGHT, page_x
from app.figures.parts import INK, SMALL_POINTS, label

# Vertical room per line of value labels, in drawing units.
LINE = 0.38
_FILL_ALPHA = 0.18


@dataclass(frozen=True)
class Series:
    """One curve of a diagram: in one theory, or one for both theories."""

    tag: str  # "" when the curve holds for both theories, else "EB" or "T"
    curve: Curve
    colour: str
    dashed: bool


@dataclass(frozen=True)
class Scale:
    """How values map to the page and how they are written."""

    baseline: float  # page y of the zero line
    units: float  # page units per SI unit of the value
    downward: bool  # True: positive values are drawn down the page
    factor: float  # SI value times factor = the shown value
    unit: str  # "kN", "kNm" or "mm"


def drawn_y(value: float, scale: Scale) -> float:
    """Where `value` lies on the page."""
    sign = -1.0 if scale.downward else 1.0
    return scale.baseline + sign * value * scale.units


def extent(series: Sequence[Series], scale: Scale) -> tuple[float, float]:
    """How far the diagram reaches above and below its zero line."""
    offsets = [drawn_y(y, scale) - scale.baseline for s in series for y in s.curve.ys]
    return max(0.0, *offsets), max(0.0, *(-o for o in offsets))


def draw_series(
    axis: Axes,
    series: Sequence[Series],
    scale: Scale,
    *,
    gid: str,
    fill: bool,
    zero_style: str = "-",
) -> None:
    """Draws the zero line and every curve; the first one filled if `fill`."""
    axis.plot(
        [LEFT, RIGHT],
        [scale.baseline] * 2,
        color=INK,
        lw=0.9,
        ls=zero_style,
        gid=f"{gid}-zero",
    )
    for i, item in enumerate(series):
        length = item.curve.xs[-1]
        xs = [page_x(x, length) for x in item.curve.xs]
        ys = [drawn_y(y, scale) for y in item.curve.ys]
        if fill and i == 0:
            axis.fill_between(
                xs, ys, scale.baseline, color=item.colour, alpha=_FILL_ALPHA, lw=0
            )
        tag = f"-{item.tag}" if item.tag else ""
        axis.plot(
            xs,
            ys,
            color=item.colour,
            lw=1.8,
            ls="--" if item.dashed else "-",
            gid=f"{gid}-curve{tag}",
        )


def _write(
    axis: Axes,
    item: Series,
    scale: Scale,
    place: tuple[str, int],
    *,
    row: int,
    rows: int,
    gid: str,
) -> None:
    """Writes one value beside its point: outside an end, or off a peak."""
    kind, i = place
    curve = item.curve
    x = page_x(curve.xs[i], curve.xs[-1])
    y = drawn_y(curve.ys[i], scale)
    text = quantity(curve.ys[i], scale.factor, scale.unit)
    if item.tag:
        text = f"{item.tag} {text}"
    # Several theories at one end are stacked, the first on top.
    stacked = y + (rows - 1 - 2 * row) * LINE / 2
    if kind == "start":
        at, ha = (LEFT - 0.15, stacked), "right"
    elif kind == "end":
        at, ha = (RIGHT + 0.15, stacked), "left"
    else:
        away = 1.0 if y >= scale.baseline else -1.0
        at, ha = (x, y + away * (0.3 + row * LINE)), "center"
    tag = f"-{item.tag}" if item.tag else ""
    name = f"{gid}-{kind}-{i}" if kind == "peak" else f"{gid}-{kind}"
    label(
        axis,
        *at,
        text,
        gid=f"{name}{tag}",
        points=SMALL_POINTS,
        ha=ha,
        colour=item.colour if item.tag else INK,
    )


def write_values(
    axis: Axes, series: Sequence[Series], scale: Scale, *, gid: str, only_largest: bool
) -> None:
    """Labels each curve's non-zero ends and peaks, or only its largest value."""
    for row, item in enumerate(series):
        if only_largest:
            ys = item.curve.ys
            i = max(range(len(ys)), key=lambda j: abs(ys[j]))
            kind = "start" if i == 0 else "end" if i == len(ys) - 1 else "peak"
            places: tuple[tuple[str, int], ...] = ((kind, i),)
        else:
            places = spots(item.curve)
        for place in places:
            _write(axis, item, scale, place, row=row, rows=len(series), gid=gid)
