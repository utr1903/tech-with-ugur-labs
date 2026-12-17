"""The XOR figures: one byte bit by bit, and the one-time pad on a message.

Every XOR figure in the lab has one row order: the key or pad on top,
then the message XORed onto it, a rule, then the result.
"""

from __future__ import annotations

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.examples import XorRows
from app.figures.parts import (
    GREEN,
    INK,
    LABEL_POINTS,
    MONO_FONT,
    ORANGE,
    canvas,
    cell,
    label,
)

BYTE_WIDTH_INCHES = 5.5
PAD_WIDTH_INCHES = 8.0

_LABEL_WIDE = 4.6
# The byte figure has short row titles, so its cells start nearer the edge.
_BYTE_LABEL_WIDE = 3.4
# Rows of the byte figure, by the y of their lower edge.
_BYTE_ROWS = {"k": 3.4, "m": 2.1, "c": 0.4}
_BYTE_HIGH = 4.8
# Rows of the pad figure; the message has its characters above it and the
# ciphertext below it.
_PAD_ROWS = {"k": 4.4, "m": 2.3, "c": 0.8}
_PAD_HIGH = 5.8
# A space is drawn as a visible sign, so a text row keeps its gaps.
_SPACE = "␣"


def _rule(axis: Axes, left: float, right: float, y: float) -> None:
    """Draws the line between the two inputs and the result."""
    axis.plot([left, right], [y, y], color=INK, linewidth=1.3)


def _char(axis: Axes, x: float, y: float, byte: int, gid: str) -> None:
    """Writes `byte` as its character, centred at (x, y)."""
    text = _SPACE if byte == 0x20 else chr(byte)
    axis.text(
        x,
        y,
        text,
        ha="center",
        va="center",
        family=MONO_FONT,
        fontsize=LABEL_POINTS,
        color=INK,
        gid=gid,
    )


def draw_xor_byte(rows: XorRows) -> Figure:
    """Draws one byte of each row as bits: k on top, then m, then c."""
    wide = _BYTE_LABEL_WIDE + 8 + 3.4
    figure, axis = canvas(BYTE_WIDTH_INCHES, wide, _BYTE_HIGH)
    key, message, result = rows.keystream[0], rows.plaintext[0], rows.ciphertext[0]
    names = {
        "k": (key, f"'{chr(key)}'", "$k$"),
        "m": (message, f"'{chr(message)}'", "$\\oplus\\ m$"),
        "c": (result, "", "$c = m \\oplus k$"),
    }
    for name, (byte, char, title) in names.items():
        y = _BYTE_ROWS[name]
        label(axis, 0.1, y + 0.5, title, gid=f"title-{name}", ha="left")
        for b in range(8):
            bit = byte >> (7 - b) & 1
            # A 1 in k flips the bit of m under it; the flipped bits of c match.
            flips = key >> (7 - b) & 1
            colour = {"k": ORANGE, "c": GREEN}.get(name) if flips else None
            cell(axis, _BYTE_LABEL_WIDE + b, y, str(bit), f"{name}-{b}", colour=colour)
        label(
            axis,
            _BYTE_LABEL_WIDE + 8.3,
            y + 0.5,
            f"{byte:02x}  {char}".rstrip(),
            ha="left",
        )
    _rule(axis, _BYTE_LABEL_WIDE, _BYTE_LABEL_WIDE + 8, 1.75)
    return figure


def draw_pad_message(rows: XorRows) -> Figure:
    """Draws the message, its pad and the ciphertext as hex, with characters."""
    size = len(rows.plaintext)
    wide = _LABEL_WIDE + size + 0.4
    figure, axis = canvas(PAD_WIDTH_INCHES, wide, _PAD_HIGH)
    titles = {"k": "$k$  pad", "m": "$\\oplus\\ m$  message", "c": "$c = m \\oplus k$"}
    data = {"k": rows.keystream, "m": rows.plaintext, "c": rows.ciphertext}
    for name, y in _PAD_ROWS.items():
        label(axis, 0.1, y + 0.5, titles[name], ha="left")
        for i, byte in enumerate(data[name]):
            colour = ORANGE if name == "k" else None
            cell(
                axis,
                _LABEL_WIDE + i,
                y,
                f"{byte:02x}",
                f"{name}-{i}",
                colour=colour,
                points=LABEL_POINTS,
            )
    for i in range(size):
        x = _LABEL_WIDE + i + 0.5
        _char(axis, x, _PAD_ROWS["m"] + 1.3, rows.plaintext[i], f"mchar-{i}")
        _char(axis, x, _PAD_ROWS["c"] - 0.35, rows.ciphertext[i], f"cchar-{i}")
    _rule(axis, _LABEL_WIDE, _LABEL_WIDE + size, _PAD_ROWS["c"] + 1.25)
    return figure
