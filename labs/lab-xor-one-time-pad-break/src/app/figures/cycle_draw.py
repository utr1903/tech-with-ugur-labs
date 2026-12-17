"""The short-key figure: a key of L bytes repeated under a message.

The key on top, each cell tinted by its position k_0 .. k_(L-1) and
named above; a bracket over every period shows where the key starts
again. Under it the message, with its characters, a rule and c.
"""

from __future__ import annotations

from matplotlib.figure import Figure

from app.figures.examples import CycleRows
from app.figures.parts import (
    BLUE,
    INK,
    LABEL_POINTS,
    ORANGE,
    PINK,
    SMALL_POINTS,
    canvas,
    cell,
    label,
)

WIDTH_INCHES = 7.0

_X = 4.6
_HIGH = 6.5
_Y = {"k": 3.8, "m": 2.1, "c": 0.4}
# One tint per key position, cycled if the key is longer than three.
_TINTS = (BLUE, ORANGE, PINK)


def draw_key_cycle(rows: CycleRows, key_length: int) -> Figure:
    """Draws k cycled, m and c = m XOR k as hex rows, key positions marked."""
    size = len(rows.plaintext)
    figure, axis = canvas(WIDTH_INCHES, _X + size + 0.4, _HIGH)
    key = rows.keystream[:key_length].decode("ascii")
    titles = {
        "k": f"$k_{{i\\ \\mathrm{{mod}}\\ L}}$  key '{key}'",
        "m": "$\\oplus\\ m$  message",
        "c": "$c$",
    }
    data = {"k": rows.keystream, "m": rows.plaintext, "c": rows.ciphertext}
    for name, y in _Y.items():
        label(axis, 0.1, y + 0.5, titles[name], ha="left")
        for i, byte in enumerate(data[name]):
            tint = _TINTS[rows.positions[i] % len(_TINTS)] if name == "k" else None
            cell(
                axis,
                _X + i,
                y,
                f"{byte:02x}",
                f"{name}-{i}",
                colour=tint,
                points=LABEL_POINTS,
            )
    for i, position in enumerate(rows.positions):
        x = _X + i + 0.5
        label(
            axis,
            x,
            _Y["k"] + 1.3,
            f"$k_{position}$",
            gid=f"pos-{i}",
            points=SMALL_POINTS,
        )
        char = rows.plaintext[i]
        label(
            axis,
            x,
            _Y["m"] + 1.25,
            "␣" if char == 0x20 else chr(char),
            gid=f"mchar-{i}",
            points=SMALL_POINTS,
        )
    # One bracket per period: the key starts again after each.
    for period, start in enumerate(range(0, size, key_length)):
        left = _X + start + 0.1
        right = _X + min(start + key_length, size) - 0.1
        top = _Y["k"] + 1.75
        axis.plot(
            [left, left, right, right],
            [top - 0.15, top, top, top - 0.15],
            color=INK,
            linewidth=1.3,
        )
        label(
            axis,
            (left + right) / 2,
            top + 0.3,
            f"period {period + 1}",
            gid=f"period-{period}",
            points=SMALL_POINTS,
        )
    axis.plot([_X, _X + size], [1.75, 1.75], color=INK, linewidth=1.3)
    return figure
