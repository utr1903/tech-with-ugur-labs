"""The lookup figures: Caesar's shifted alphabet and the substitution table.

Both read top to bottom: the plain alphabet x, an arrow down in every
column the message uses, the letter each x encrypts to, and then the
message m above its encryption c.
"""

from __future__ import annotations

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.examples import Lookup
from app.figures.parts import (
    BLUE,
    INK,
    SMALL_POINTS,
    arrow,
    canvas,
    cell,
    label,
)

WIDTH_INCHES = 8.0
# Room on the left for the row titles, in cells.
LABEL_WIDE = 1.9
_WIDE = LABEL_WIDE + 26 + 0.2


def _table(axis: Axes, lookup: Lookup, lower: tuple[str, str], top: float) -> None:
    """Draws x at `top`, the image row 2 cells below, arrows where used."""
    name, title = lower
    bottom = top - 2.0
    label(axis, 0.1, top + 0.5, "$x$", gid="title-x", ha="left")
    label(axis, 0.1, bottom + 0.5, title, gid=f"title-{name}", ha="left")
    for j, (plain, cipher) in enumerate(zip(lookup.plain, lookup.cipher, strict=True)):
        x = LABEL_WIDE + j
        # Only the columns of letters in the message are used, so only
        # those are tinted and joined by an arrow.
        used = plain in lookup.message
        colour = BLUE if used else None
        cell(axis, x, top, plain, f"x-{j}", colour=colour)
        cell(axis, x, bottom, cipher, f"{name}-{j}", colour=colour)
        if used:
            arrow(axis, (x + 0.5, top), (x + 0.5, bottom + 1.0))


def _message(axis: Axes, lookup: Lookup, top: float) -> None:
    """Draws the message m at `top` and its encryption c 1.3 cells below."""
    rows = (("m", lookup.message, top), ("c", lookup.encrypted, top - 1.3))
    for name, letters, y in rows:
        label(axis, 0.1, y + 0.5, f"${name}$", gid=f"title-{name}", ha="left")
        for i, letter in enumerate(letters):
            cell(axis, LABEL_WIDE + i, y, letter, f"{name}-{i}")


def draw_caesar(lookup: Lookup, k: int) -> Figure:
    """Draws the alphabet over the alphabet shifted by `k`, and the message."""
    figure, axis = canvas(WIDTH_INCHES, _WIDE, 8.6)
    label(
        axis,
        LABEL_WIDE,
        8.15,
        f"$k = {k}$:   $y = (x + {k})\\ \\mathrm{{mod}}\\ 26$",
        gid="formula",
        ha="left",
    )
    for j in range(26):
        label(
            axis,
            LABEL_WIDE + j + 0.5,
            7.55,
            str(j),
            gid=f"num-{j}",
            points=SMALL_POINTS,
        )
    _table(axis, lookup, ("y", "$y$"), 6.2)
    # Where y passes Z and starts again at A: a mark on the column edge.
    wrap = LABEL_WIDE + lookup.cipher.index("A")
    axis.plot([wrap, wrap], [3.85, 4.2], color=INK, linewidth=1.3)
    label(axis, wrap, 3.6, "Z → A", gid="wrap", points=SMALL_POINTS)
    _message(axis, lookup, 1.9)
    return figure


def draw_substitution(lookup: Lookup) -> Figure:
    """Draws the alphabet over its substitution table, and the message."""
    figure, axis = canvas(WIDTH_INCHES, _WIDE, 7.8)
    label(
        axis,
        LABEL_WIDE,
        7.35,
        "the key $\\pi$ of the lab's run with SEED 1",
        gid="key",
        ha="left",
    )
    _table(axis, lookup, ("pi", "$\\pi(x)$"), 5.8)
    _message(axis, lookup, 2.1)
    # A letter that repeats in m repeats in c: bracket each double under c.
    doubles = [
        i
        for i in range(len(lookup.message) - 1)
        if lookup.message[i] == lookup.message[i + 1]
    ]
    pairs = []
    for n, i in enumerate(doubles):
        left, right = LABEL_WIDE + i + 0.1, LABEL_WIDE + i + 1.9
        axis.plot(
            [left, left, right, right],
            [0.75, 0.6, 0.6, 0.75],
            color=INK,
            gid=f"double-{n}",
        )
        pairs.append(f"{lookup.message[i] * 2} → {lookup.encrypted[i] * 2}")
    label(
        axis,
        LABEL_WIDE + len(lookup.message) + 0.6,
        1.3,
        f"{' and '.join(pairs)}: same letter, same disguise",
        gid="double-note",
        ha="left",
        points=SMALL_POINTS,
    )
    return figure
