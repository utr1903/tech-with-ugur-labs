"""The LCG figure: states become words, words become keystream bytes.

Top: the chain rho_0 -> rho_1 -> rho_2, each arrow labelled with the sum
before the reduction. Below each state, its word as four bytes, most
significant first: that row is the keystream z. Under it the message m
and the ciphertext c = m XOR z, byte by byte. On the right, the one
byte that the first word changes, drawn bit by bit.
"""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.examples import LcgStep, XorRows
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
)
from app.generators.lcg import LcgKey

WIDTH_INCHES = 8.0
# Keystream byte 3, the low byte of the first word: 6d XOR 06 = 6b.
EXPANDED_OFFSET = 3

_WIDE = 22.4
_HIGH = 7.8
_BYTE_WIDE = 1.3
_BYTES_X = 3.8  # the first byte cell
_WORD_GAP = 0.4
_BIT_WIDE = 0.7
_BITS_X = 15.4  # the first cell of the expanded byte
_CHAIN_Y = 5.8
_ROWS_Y = {"z": 4.0, "m": 2.7, "c": 1.0}


def _byte_x(offset: int) -> float:
    """Returns where keystream byte `offset` starts; words have a gap between."""
    return _BYTES_X + offset * _BYTE_WIDE + (offset // 4) * _WORD_GAP


def _chain(axis: Axes, key: LcgKey, steps: Sequence[LcgStep]) -> None:
    """Draws rho_0 -> rho_1 -> ..., each state above its word."""
    positions = [1.6] + [_byte_x(4 * s.index) + 2 * _BYTE_WIDE - 0.65 for s in steps]
    states = [steps[0].before] + [s.after for s in steps]
    for i, (x, state) in enumerate(zip(positions, states, strict=True)):
        label(axis, x + 0.65, _CHAIN_Y + 1.4, f"$\\rho_{i}$")
        cell(axis, x, _CHAIN_Y, str(state), f"state-{i}", colour=BLUE, width=1.3)
    for s in steps:
        start, end = positions[s.index] + 1.3, positions[s.index + 1]
        middle = (start + end) / 2
        arrow(axis, (start, _CHAIN_Y + 0.5), (end, _CHAIN_Y + 0.5))
        sum_text = f"{key.multiplier}·{s.before} + {key.increment} = {s.product_sum}"
        label(
            axis,
            middle,
            _CHAIN_Y + 0.85,
            sum_text,
            gid=f"sum-{s.index}",
            points=SMALL_POINTS,
        )
        label(axis, middle, _CHAIN_Y + 0.15, f"mod {key.modulus}", points=SMALL_POINTS)
        _word_bracket(axis, s.index, positions[s.index + 1] + 0.65)


def _word_bracket(axis: Axes, word: int, state_x: float) -> None:
    """Points from a state to its word: a bracket over its four bytes."""
    # The new state is written out as the next four keystream bytes.
    left = _byte_x(4 * word) + 0.1
    right = _byte_x(4 * word) + 4 * _BYTE_WIDE - 0.1
    top = _ROWS_Y["z"] + 1.3
    xs = [left, left, right, right]
    ys = [top - 0.2, top, top, top - 0.2]
    axis.plot(xs, ys, color=INK, linewidth=1.3)
    arrow(axis, (state_x, _CHAIN_Y), (state_x, top))


def _byte_rows(axis: Axes, steps: Sequence[LcgStep], rows: XorRows) -> None:
    """Draws z, m and c as rows of bytes in hex, words grouped by four."""
    label(axis, 0.1, _ROWS_Y["z"] + 0.5, "$z$  keystream", ha="left")
    for s in steps:
        for b, byte in enumerate(s.word):
            colour = ORANGE if byte else None
            cell(
                axis,
                _byte_x(4 * s.index + b),
                _ROWS_Y["z"],
                f"{byte:02x}",
                f"word-{s.index}-{b}",
                colour=colour,
                width=_BYTE_WIDE,
            )
    label(axis, 0.1, _ROWS_Y["m"] + 0.5, "$\\oplus\\ m$  message", ha="left")
    label(axis, 0.1, _ROWS_Y["c"] + 0.5, "$c = m \\oplus z$", ha="left")
    for o, (plain, key, ciphered) in enumerate(
        zip(rows.plaintext, rows.keystream, rows.ciphertext, strict=True)
    ):
        x = _byte_x(o)
        cell(axis, x, _ROWS_Y["m"], f"{plain:02x}", f"m-{o}", width=_BYTE_WIDE)
        cell(
            axis,
            x,
            _ROWS_Y["c"],
            f"{ciphered:02x}",
            f"c-{o}",
            colour=GREEN if key else None,
            width=_BYTE_WIDE,
        )
        label(axis, x + _BYTE_WIDE / 2, 0.5, f"o={o}", points=SMALL_POINTS)
    rule_y = _ROWS_Y["c"] + 1.3
    axis.plot(
        [_BYTES_X, _byte_x(7) + _BYTE_WIDE], [rule_y, rule_y], color=INK, linewidth=1.3
    )


def _expanded(axis: Axes, rows: XorRows) -> None:
    """Draws keystream byte EXPANDED_OFFSET of z, m and c bit by bit."""
    o = EXPANDED_OFFSET
    label(axis, _BITS_X + 4 * _BIT_WIDE, _CHAIN_Y + 0.5, f"byte o={o} in bits")
    values = {"z": rows.keystream[o], "m": rows.plaintext[o], "c": rows.ciphertext[o]}
    flips = [values["z"] >> (7 - b) & 1 for b in range(8)]
    tints = {"z": ORANGE, "m": None, "c": GREEN}
    for row, byte in values.items():
        y = _ROWS_Y[row]
        for b in range(8):
            colour = tints[row] if flips[b] else None
            cell(
                axis,
                _BITS_X + b * _BIT_WIDE,
                y,
                str(byte >> (7 - b) & 1),
                f"bit-{row}-{b}",
                colour=colour,
                width=_BIT_WIDE,
            )
        label(axis, _BITS_X + 8 * _BIT_WIDE + 0.2, y + 0.5, f"{byte:02x}", ha="left")
    rule_y = _ROWS_Y["c"] + 1.3
    axis.plot(
        [_BITS_X, _BITS_X + 8 * _BIT_WIDE], [rule_y, rule_y], color=INK, linewidth=1.3
    )


def draw_lcg_words(key: LcgKey, steps: Sequence[LcgStep], rows: XorRows) -> Figure:
    """Draws the states of `steps`, their words as bytes, and c = m XOR z."""
    figure, axis = canvas(WIDTH_INCHES, _WIDE, _HIGH)
    _chain(axis, key, steps)
    _byte_rows(axis, steps, rows)
    _expanded(axis, rows)
    return figure
