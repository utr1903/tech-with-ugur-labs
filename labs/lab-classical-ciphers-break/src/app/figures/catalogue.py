"""Every figure of the README, once: its file name and how to draw it.

The `figures` command writes them all and the render test draws them
all, so both read this one list and cannot drift apart.
"""

from __future__ import annotations

from collections.abc import Callable

from matplotlib.figure import Figure

from app.figures.alphabet_draw import draw_caesar, draw_substitution
from app.figures.examples import (
    CAESAR_KEY,
    CAESAR_TEXT,
    SUBSTITUTION_SEED,
    SUBSTITUTION_TEXT,
    VIGENERE_KEY,
    VIGENERE_TEXT,
    caesar_lookup,
    substitution_lookup,
    vigenere_columns,
    vigenere_rows,
)
from app.figures.vigenere_draw import draw_vigenere_columns, draw_vigenere_key


def _caesar() -> Figure:
    """ROT13 on ATTACKATDAWN."""
    return draw_caesar(caesar_lookup(CAESAR_TEXT, CAESAR_KEY), CAESAR_KEY)


def _substitution() -> Figure:
    """The key of SEED 1 on HATASSOON."""
    return draw_substitution(substitution_lookup(SUBSTITUTION_TEXT, SUBSTITUTION_SEED))


def _vigenere_key() -> Figure:
    """LEMON written over ATTACKATDAWN."""
    rows = vigenere_rows(VIGENERE_TEXT, VIGENERE_KEY)
    return draw_vigenere_key(rows, len(VIGENERE_KEY))


def _vigenere_columns() -> Figure:
    """ATTACKATDAWN under LEMON, split into its five Caesars."""
    rows = vigenere_rows(VIGENERE_TEXT, VIGENERE_KEY)
    return draw_vigenere_columns(vigenere_columns(rows, len(VIGENERE_KEY)))


FIGURES: tuple[tuple[str, Callable[[], Figure]], ...] = (
    ("caesar-shift.svg", _caesar),
    ("substitution-table.svg", _substitution),
    ("vigenere-key.svg", _vigenere_key),
    ("vigenere-columns.svg", _vigenere_columns),
)

FIGURE_FILES = tuple(name for name, _ in FIGURES)
