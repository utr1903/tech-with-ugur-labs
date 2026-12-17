"""The Vigenère figures: the key over its plaintext, and its L Caesars.

A key position keeps one tint in both figures, so the reader can follow
k_0's letters from the repeated key into the first of the Caesars.
"""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.ciphers.alphabet import to_symbols
from app.figures.examples import Column, VigenereRows
from app.figures.parts import (
    INK,
    KEY_COLOURS,
    SMALL_POINTS,
    arrow,
    canvas,
    cell,
    label,
)

KEY_WIDTH_INCHES = 6.0
COLUMNS_WIDTH_INCHES = 6.5
# Room on the left for the row titles, in cells.
LABEL_WIDE = 3.0
# Rows of the key figure, by the y of their lower edge.
_KEY_ROWS = {"m": 3.7, "k": 2.4, "c": 0.6}
_KEY_HIGH = 6.3
# The columns figure: title band, gap for the arrow, one row per key letter.
_TITLE_WIDE = 4.6
_ARROW_WIDE = 1.6
_ROW_STEP = 1.4


def _bracket(axis: Axes, left: float, right: float, y: float) -> None:
    """Draws a bracket open downwards from `left` to `right` at height y."""
    axis.plot([left, left, right, right], [y - 0.15, y, y, y - 0.15], color=INK)


def draw_vigenere_key(rows: VigenereRows, key_length: int) -> Figure:
    """Draws m, the key repeated under it and c, tinted by key position."""
    size = len(rows.plaintext)
    figure, axis = canvas(KEY_WIDTH_INCHES, LABEL_WIDE + size + 0.3, _KEY_HIGH)
    titles = {
        "m": "$m_i$",
        "k": f"$+\\ k_{{i\\ \\mathrm{{mod}}\\ {key_length}}}$",
        "c": "$c_i$",
    }
    data = {"m": rows.plaintext, "k": rows.keystream, "c": rows.ciphertext}
    for name, y in _KEY_ROWS.items():
        label(axis, 0.1, y + 0.5, titles[name], gid=f"title-{name}", ha="left")
        for i, letter in enumerate(data[name]):
            # The key letter and the letter it produced share a tint.
            colour = None if name == "m" else KEY_COLOURS[rows.positions[i]]
            cell(axis, LABEL_WIDE + i, y, letter, f"{name}-{i}", colour=colour)
    label(axis, 0.1, 5.1, "$i$", ha="left")
    for i in range(size):
        label(
            axis, LABEL_WIDE + i + 0.5, 5.1, str(i), gid=f"i-{i}", points=SMALL_POINTS
        )
    # The rule between the two inputs and the result.
    axis.plot([LABEL_WIDE, LABEL_WIDE + size], [2.05, 2.05], color=INK, linewidth=1.3)
    # One bracket per full period: the key restarts at each one's left end.
    for n in range(size // key_length):
        left = LABEL_WIDE + n * key_length
        _bracket(axis, left + 0.05, left + key_length - 0.05, 5.6)
        first, last = n * key_length, (n + 1) * key_length - 1
        label(
            axis,
            left + key_length / 2,
            5.9,
            f"$i = {first} \\dots {last}$",
            gid=f"period-{n}",
            points=SMALL_POINTS,
        )
    return figure


def draw_vigenere_columns(columns: Sequence[Column]) -> Figure:
    """Draws each key position's letters before and after its shift."""
    widest = max(len(c.plain) for c in columns)
    after = _TITLE_WIDE + widest + _ARROW_WIDE
    wide = after + widest + 3.6
    high = len(columns) * _ROW_STEP + 0.4
    figure, axis = canvas(COLUMNS_WIDTH_INCHES, wide, high)
    for column in columns:
        p = column.position
        y = high - 0.3 - (p + 1) * _ROW_STEP + 0.2
        shift = to_symbols(column.key_letter)[0]
        title = f"$k_{p}$ = {column.key_letter}  (shift {shift})"
        label(axis, 0.1, y + 0.5, title, gid=f"title-{p}", ha="left")
        colour = KEY_COLOURS[p]
        for j, (plain, cipher) in enumerate(
            zip(column.plain, column.cipher, strict=True)
        ):
            cell(axis, _TITLE_WIDE + j, y, plain, f"pm-{p}-{j}")
            cell(axis, after + j, y, cipher, f"pc-{p}-{j}", colour=colour)
        arrow(axis, (_TITLE_WIDE + widest + 0.3, y + 0.5), (after - 0.3, y + 0.5))
        indices = ", ".join(str(i) for i in column.indices)
        label(
            axis,
            after + widest + 0.4,
            y + 0.5,
            f"$i$ = {indices}",
            gid=f"idx-{p}",
            ha="left",
            points=SMALL_POINTS,
        )
    return figure
