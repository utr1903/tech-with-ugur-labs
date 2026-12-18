"""Figures: the curves of every load case, read from the answer key.

Used by the load-case and comparison figures of the lecture. A curve is
one field of one exact solution sampled along the member in SI units
(m, N, N m); the values are rounded to 9 significant digits so the
drawing never depends on the last bits of a floating-point sum.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from answer_key import SOLUTIONS
from app.cases.catalogue import case_named
from app.errors import FigureError
from app.reference.section import REFERENCE, Section, numbers
from app.symbols import KEY_NAMES

# A value this small next to the largest of its curve counts as zero.
_ZERO = 1e-9


@dataclass(frozen=True)
class Curve:
    """One field sampled along the member: positions and values, in SI."""

    xs: tuple[float, ...]
    ys: tuple[float, ...]


def significant(value: float, digits: int = 9) -> float:
    """Rounds `value` to `digits` significant digits."""
    return float(f"{value:.{digits}g}")


def sample(
    case: str,
    theory: str,
    field: str,
    section: Section = REFERENCE,
    points: int = 101,
    *,
    jump_at: float | None = None,
) -> Curve:
    """Samples one field of one exact solution at `points` evenly spaced x.

    With `jump_at` (a point force's position, on the grid) the field is
    sampled there twice: first just below it, the left-hand value, then
    at it, the right-hand value, so a jump is drawn vertical.
    """
    solution = SOLUTIONS.get((case, theory))
    if solution is None:
        raise FigureError(f"the answer key has no {theory!r} solution of {case!r}")
    if field not in solution.fields:
        raise FigureError(f"the {theory!r} solution of {case!r} has no {field!r}")
    function = solution.fields[field]
    # The answer key spells symbols its own way (kGA, q0); give each
    # function exactly the parameters its module declares.
    by_name = {KEY_NAMES[s]: v for s, v in numbers(case_named(case), section).items()}
    parameters = {name: by_name[name] for name in solution.parameters}
    length = section.length
    grid = [length * i / (points - 1) for i in range(points)]
    if jump_at is not None and jump_at not in grid:
        raise FigureError(f"the jump at x = {jump_at} is not on the sampling grid")
    # (where x is drawn, where the field is evaluated)
    places = [(x, x) for x in grid]
    if jump_at is not None:
        i = grid.index(jump_at)
        places.insert(i, (jump_at, math.nextafter(jump_at, -math.inf)))
    return Curve(
        xs=tuple(x for x, _ in places),
        ys=tuple(significant(function(at, **parameters)) for _, at in places),
    )


def largest(curves: Sequence[Curve]) -> float:
    """The largest magnitude any of `curves` reaches."""
    return max(abs(y) for curve in curves for y in curve.ys)


def magnification(curves: Sequence[Curve], span: float) -> float:
    """The 1-2-5 number that makes the largest displacement about span/8.

    It is the largest of 1, 2, 5, 10, 20, ... for which the magnified
    largest displacement stays at or under span/8, so the drawn shape is
    between span/20 and span/8 deep.
    """
    peak = largest(curves)
    if peak == 0:
        raise FigureError("nothing to magnify: every displacement is zero")
    target = span / 8 / peak
    decade = math.floor(math.log10(target))
    candidates = [
        mantissa * 10.0**exponent
        for exponent in (decade - 1, decade, decade + 1)
        for mantissa in (1, 2, 5)
    ]
    # A hair of tolerance, so a target that is itself 1-2-5 is kept.
    return max(c for c in candidates if c <= target * (1 + 1e-12))


def quantity(value: float, factor: float, unit: str) -> str:
    """`value` times `factor` to 3 significant digits, with a true minus sign."""
    return f"{value * factor:.3g} {unit}".replace("-", "\N{MINUS SIGN}")


def spots(curve: Curve) -> tuple[tuple[str, int], ...]:
    """Where a curve's values are worth labelling, as (kind, index) pairs.

    The two ends unless they are zero, and every interior extreme: a run
    of equal values (often one point, two when the true peak falls
    between samples) whose neighbours on both sides are lower, or both
    higher. A run that reaches an end, such as either side of a jump, is
    not an extreme; the run is labelled at its first point.
    """
    ys = curve.ys
    tiny = _ZERO * largest([curve])
    found: list[tuple[str, int]] = []
    if abs(ys[0]) > tiny:
        found.append(("start", 0))
    first = 0
    while first < len(ys):
        last = first
        while last + 1 < len(ys) and ys[last + 1] == ys[first]:
            last += 1
        if first > 0 and last < len(ys) - 1:
            before, here, after = ys[first - 1], ys[first], ys[last + 1]
            if (here - before) * (here - after) > 0:
                found.append(("peak", first))
        first = last + 1
    if abs(ys[-1]) > tiny:
        found.append(("end", len(ys) - 1))
    return tuple(found)
