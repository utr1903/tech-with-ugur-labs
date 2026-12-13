"""Shared formatting for the "what you should see" output of every step.

Every step prints short, aligned, plain text; the helpers here keep that
shape the same everywhere: shortened letters, labelled lines, tables.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from app.ciphers.alphabet import to_letters
from app.output import write_line

# What `add_subparsers` returns: each command module adds its parser here.
type Subparsers = argparse._SubParsersAction[argparse.ArgumentParser]

# How many letters of a long text the reader sees.
PREVIEW_LETTERS = 60

# Width of the label column on labelled lines, unless a step needs more.
LABEL_WIDTH = 12


def preview(letters: str) -> str:
    """Shortens `letters` to the first PREVIEW_LETTERS, marking the cut."""
    # The "..." tells the reader the text goes on.
    if len(letters) <= PREVIEW_LETTERS:
        return letters
    return letters[:PREVIEW_LETTERS] + "..."


def labelled(label: str, value: str, *, width: int = LABEL_WIDTH) -> None:
    """Writes `value` indented under a left-aligned `label` of `width`."""
    write_line(f"  {label:<{width}}{value}")


def letters_key(key: Sequence[int]) -> str:
    """Writes a key over A-Z as letters followed by its numbers."""
    # k_j in 0..25 is the letter at position k_j of the alphabet.
    return f"{to_letters(key)}   ({' '.join(str(k) for k in key)})"


def hex_key(key: Sequence[int]) -> str:
    """Writes a byte key as hexadecimal digits."""
    # Each key symbol is a byte, so two hex digits each.
    return bytes(key).hex()


def table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    """Writes `rows` under `header`, each column as wide as its widest cell."""
    # Width per column = the longest cell, header included.
    widths = [
        max(len(cell) for cell in column) for column in zip(header, *rows, strict=True)
    ]
    for row in (header, *rows):
        cells = (cell.rjust(w) for cell, w in zip(row, widths, strict=True))
        write_line("  " + "  ".join(cells).rstrip())
