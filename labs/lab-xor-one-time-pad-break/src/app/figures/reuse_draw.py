"""The pad-reuse figures: the pad cancelling, and a crib dragged over the XOR.

Left, what Alice holds: the pad and two messages, each XORed with it.
Right, what Eve sees on the wire: two ciphertexts, and their XOR, which
equals the XOR of the messages cell for cell. The second figure slides
the crib along that XOR one offset per row.
"""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.examples import CribRow, ReuseRows
from app.figures.parts import (
    GREEN,
    INK,
    ORANGE,
    SMALL_POINTS,
    arrow,
    canvas,
    cell,
    label,
)

REUSE_WIDTH_INCHES = 8.0
CRIB_WIDTH_INCHES = 6.0

# The reuse figure, in cells: two blocks of five, side by side, and the
# pad between them, apart from both, so that above each rule stand only
# the two rows XORed into the row below it.
_LEFT_X = 3.2
_PAD_X = 8.8
_RIGHT_X = 14.4
_REUSE_WIDE = 22.4
_REUSE_HIGH = 7.6
_Y = {"pad": 5.6, "m1": 4.0, "m2": 2.7, "result": 0.9}

# The crib figure, in cells.
_CRIB_X = 3.4
_CRIB_HIGH = 7.0
_CRIB_TOP = 5.6
_CRIB_STEP = 1.25


def _row(
    axis: Axes,
    x: float,
    y: float,
    name: str,
    data: bytes,
    colour: str | None = None,
    tinted: int | None = None,
) -> None:
    """Draws `data` as hex cells from (x, y); `tinted` picks one cell to tint."""
    for i, byte in enumerate(data):
        shade = GREEN if i == tinted else colour
        cell(axis, x + i, y, f"{byte:02x}", f"{name}-{i}", colour=shade)


def _rule(axis: Axes, x: float, size: int, y: float) -> None:
    """Draws the line above a result row."""
    axis.plot([x, x + size], [y, y], color=INK, linewidth=1.3)


def draw_pad_reuse(rows: ReuseRows) -> Figure:
    """Draws two messages under one pad and the two XORs that agree."""
    size = len(rows.pad)
    figure, axis = canvas(REUSE_WIDTH_INCHES, _REUSE_WIDE, _REUSE_HIGH)
    zero = rows.c_xor.index(0) if 0 in rows.c_xor else None
    label(axis, _LEFT_X + size / 2, 7.15, "alice: two messages")
    label(axis, _RIGHT_X + size / 2, 7.15, "eve: the wire")
    label(axis, _PAD_X + size / 2, 7.15, "$k$, the pad", gid="title-pad")
    _row(axis, _PAD_X, _Y["pad"], "pad", rows.pad, ORANGE)
    for name, message, cipher in (("1", rows.m1, rows.c1), ("2", rows.m2, rows.c2)):
        y = _Y[f"m{name}"]
        text = message.decode("ascii")
        # The second row is XORed onto the first: the series' row order.
        xor = "\\oplus\\ " if name == "2" else ""
        label(
            axis,
            0.1,
            y + 0.5,
            f"${xor}m_{name}$ '{text}'",
            gid=f"title-m{name}",
            ha="left",
        )
        _row(axis, _LEFT_X, y, f"m{name}", message)
        # Each message XOR the pad is the ciphertext on the wire.
        arrow(axis, (_LEFT_X + size + 0.2, y + 0.5), (_RIGHT_X - 0.2, y + 0.5))
        label(
            axis,
            (_LEFT_X + size + _RIGHT_X) / 2,
            y + 0.8,
            "$\\oplus\\ k$",
            points=SMALL_POINTS,
        )
        label(
            axis,
            _RIGHT_X + size + 0.2,
            y + 0.5,
            f"${xor}c_{name}$",
            gid=f"title-c{name}",
            ha="left",
        )
        _row(axis, _RIGHT_X, y, f"c{name}", cipher)
    result = _Y["result"]
    for x in (_LEFT_X, _RIGHT_X):
        _rule(axis, x, size, result + 1.35)
    label(axis, 0.1, result + 0.5, "$m_1 \\oplus m_2$", ha="left")
    _row(axis, _LEFT_X, result, "mx", rows.m_xor, tinted=zero)
    label(axis, (_LEFT_X + size + _RIGHT_X) / 2, result + 0.5, "=")
    _row(axis, _RIGHT_X, result, "cx", rows.c_xor, tinted=zero)
    label(axis, _RIGHT_X + size + 0.2, result + 0.5, "$c_1 \\oplus c_2$", ha="left")
    if zero is not None:
        x = _RIGHT_X + zero + 0.5
        label(
            axis,
            x,
            0.4,
            "00: the same byte in $m_1$ and $m_2$",
            gid="same",
            points=SMALL_POINTS,
        )
    return figure


def draw_crib_drag(c_xor: bytes, crib: bytes, rows: Sequence[CribRow]) -> Figure:
    """Draws c_1 XOR c_2, then the crib at each offset and what it reveals."""
    wide = _CRIB_X + len(c_xor) + 5.2
    figure, axis = canvas(CRIB_WIDTH_INCHES, wide, _CRIB_HIGH)
    label(axis, 0.1, _CRIB_TOP + 0.5, "$c_1 \\oplus c_2$", ha="left")
    _row(axis, _CRIB_X, _CRIB_TOP, "x", c_xor)
    reveal_x = _CRIB_X + len(c_xor) + 0.4
    label(axis, reveal_x, _CRIB_TOP + 0.5, "reveals", ha="left")
    for row in rows:
        y = _CRIB_TOP - _CRIB_STEP * (row.offset + 1)
        label(axis, 0.1, y + 0.5, f"$i = {row.offset}$", ha="left")
        for j, byte in enumerate(crib):
            colour = GREEN if row.true else None
            cell(
                axis,
                _CRIB_X + row.offset + j,
                y,
                chr(byte),
                f"crib-{row.offset}-{j}",
                colour=colour,
            )
        label(
            axis,
            reveal_x,
            y + 0.5,
            row.revealed.decode("ascii"),
            gid=f"rev-{row.offset}",
            ha="left",
        )
        if row.true:
            label(
                axis,
                reveal_x + 1.0,
                y + 0.5,
                "the end of $m_2$",
                gid=f"true-{row.offset}",
                points=SMALL_POINTS,
                ha="left",
            )
    return figure
