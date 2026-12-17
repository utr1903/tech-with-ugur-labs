"""The LFSR figures: the register step by step, and its bits XORed onto a message.

The register is drawn as the README describes it: cell r holds
sigma_{i+r}, the oldest bit sits on the left and leaves as output, the
tapped cells are XORed into the new bit, which enters on the right.
"""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.examples import LfsrFrame, XorRows
from app.figures.parts import (
    BLUE,
    GREEN,
    INK,
    ORANGE,
    SMALL_POINTS,
    arrow,
    canvas,
    cell,
    label,
    xor_node,
)

STEPS_WIDTH_INCHES = 7.0
XOR_WIDTH_INCHES = 8.0

# The register figure, in cells: where each part of a row sits.
_ROW_HIGH = 2.5
_HEADER_HIGH = 1.0
_FOOT_HIGH = 0.4  # room under the last XOR node
_OUT_X = 1.4  # the output cell
_REGISTER_X = 3.0  # the first register cell
_NEW_X = 8.1  # the new-bit cell, above the XOR node
_STEPS_WIDE = 9.4
_BUS_DROP = 1.15  # how far below a row's centre the taps meet

# The XOR figure, in cells.
_LABEL_WIDE = 4.6
_BYTE_WIDE = 8.5  # eight cells and a gap
_XOR_HIGH = 4.8


def _recurrence(frame: LfsrFrame, length: int) -> str:
    """Returns the rule for the new bit, such as sigma_{i+4} = sigma_{i+1} + sigma_i."""
    terms = " \\oplus ".join(
        f"\\sigma_{{i+{r}}}" if r else "\\sigma_i" for r in reversed(frame.taps)
    )
    return f"$\\sigma_{{i+{length}}} = {terms}$"


def _register_row(axis: Axes, frame: LfsrFrame, centre: float) -> None:
    """Draws one step: output, register, taps, XOR and the new bit."""
    length = len(frame.cells)
    bottom = centre - 0.5
    above = centre + 0.8
    label(axis, 0.05, centre, f"step {frame.step}", ha="left")
    # The oldest bit leaves on the left.
    label(axis, _OUT_X + 0.5, above, "out", points=SMALL_POINTS)
    cell(axis, _OUT_X, bottom, str(frame.output_bit), f"out-{frame.step}", colour=GREEN)
    arrow(axis, (_REGISTER_X, centre), (_OUT_X + 1, centre))
    bus = centre - _BUS_DROP
    xor_x = _NEW_X + 0.5
    for r, bit in enumerate(frame.cells):
        x = _REGISTER_X + r
        label(
            axis, x + 0.5, above, f"$\\sigma_{{{frame.step + r}}}$", points=SMALL_POINTS
        )
        tapped = r in frame.taps
        cell(
            axis,
            x,
            bottom,
            str(bit),
            f"cell-{frame.step}-{r}",
            colour=BLUE if tapped else None,
        )
        if tapped:
            # tau_j taps cell L - j; the label names it in text, not only colour.
            arrow(axis, (x + 0.5, bottom), (x + 0.5, bus), head=False)
            label(
                axis,
                x + 0.6,
                centre - 0.85,
                f"$\\tau_{{{length - r}}}$",
                gid=f"tap-{frame.step}-{r}",
                points=SMALL_POINTS,
                ha="left",
                colour=BLUE,
            )
    arrow(
        axis,
        (_REGISTER_X + min(frame.taps) + 0.5, bus),
        (xor_x - 0.28, bus),
        head=False,
    )
    xor_node(axis, xor_x, bus)
    # The XOR is the new bit, which enters the register on the right.
    arrow(axis, (xor_x, bus + 0.28), (xor_x, bottom))
    label(
        axis, xor_x, above, f"$\\sigma_{{{frame.step + length}}}$", points=SMALL_POINTS
    )
    cell(
        axis,
        _NEW_X,
        bottom,
        str(frame.feedback_bit),
        f"new-{frame.step}",
        colour=ORANGE,
    )
    arrow(axis, (_NEW_X, centre), (_REGISTER_X + length, centre))


def draw_lfsr_steps(frames: Sequence[LfsrFrame]) -> Figure:
    """Draws the register at each frame, one row per step, top to bottom."""
    high = _HEADER_HIGH + _ROW_HIGH * len(frames) + _FOOT_HIGH
    figure, axis = canvas(STEPS_WIDTH_INCHES, _STEPS_WIDE, high)
    length = len(frames[0].cells)
    label(
        axis, 0.05, high - 0.5, f"new bit {_recurrence(frames[0], length)}", ha="left"
    )
    for k, frame in enumerate(frames):
        _register_row(axis, frame, high - _HEADER_HIGH - _ROW_HIGH * k - 1.0)
    return figure


def _bit_row(
    axis: Axes,
    name: str,
    data: bytes,
    y: float,
    colours: Sequence[str | None],
    *,
    note: str = "",
) -> None:
    """Draws `data` as bits, most significant first, then its bytes in hex."""
    for i, byte in enumerate(data):
        for b in range(8):
            x = _LABEL_WIDE + i * _BYTE_WIDE + b
            cell(
                axis,
                x,
                y,
                str(byte >> (7 - b) & 1),
                f"{name}-{i}-{b}",
                colour=colours[8 * i + b],
            )
    hex_x = _LABEL_WIDE + len(data) * _BYTE_WIDE + 0.2
    label(axis, hex_x, y + 0.5, f"{data.hex(' ')}  {note}".rstrip(), ha="left")


def draw_lfsr_xor(rows: XorRows) -> Figure:
    """Draws m, z and c = m XOR z as rows of bits."""
    size = len(rows.plaintext)
    wide = _LABEL_WIDE + size * _BYTE_WIDE + 3.4
    figure, axis = canvas(XOR_WIDTH_INCHES, wide, _XOR_HIGH)
    flips = [rows.keystream[i // 8] >> (7 - i % 8) & 1 for i in range(8 * size)]
    # The keystream on top, as in the LCG figure, then the message and c.
    label(axis, 0.1, 3.9, "$z$  keystream", ha="left")
    _bit_row(axis, "z", rows.keystream, 3.4, [ORANGE if f else None for f in flips])
    label(axis, 0.1, 2.6, "$\\oplus\\ m$  message", ha="left")
    text = rows.plaintext.decode("ascii")
    _bit_row(axis, "m", rows.plaintext, 2.1, [None] * 8 * size, note=f"'{text}'")
    line_end = _LABEL_WIDE + size * _BYTE_WIDE - 0.5
    axis.plot([_LABEL_WIDE, line_end], [1.75, 1.75], color=INK, linewidth=1.3)
    label(axis, 0.1, 0.9, "$c = m \\oplus z$", ha="left")
    _bit_row(axis, "c", rows.ciphertext, 0.4, [GREEN if f else None for f in flips])
    return figure
