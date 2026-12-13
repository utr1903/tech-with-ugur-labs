"""Shared formatting for the "what you should see" output of every step.

Every step prints short, aligned, plain text; the helpers here keep that
shape the same everywhere: shortened text, labelled lines, tables.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from app.output import write_line

# What `add_subparsers` returns: each command module adds its parser here.
type Subparsers = argparse._SubParsersAction[argparse.ArgumentParser]

# How many characters of a long text the reader sees.
PREVIEW_LIMIT = 60

# Width of the label column on labelled lines, unless a step needs more.
LABEL_WIDTH = 12


def preview(text: str) -> str:
    """Shortens `text` to the first PREVIEW_LIMIT, marking the cut."""
    # The "..." tells the reader the text goes on.
    if len(text) <= PREVIEW_LIMIT:
        return text
    return text[:PREVIEW_LIMIT] + "..."


def as_text(data: bytes) -> str:
    """Shows bytes as text, each non-printable byte as a dot."""
    # Recovered bytes may be wrong or binary; a dot keeps the line readable.
    return "".join(chr(b) if 0x20 <= b < 0x7F else "." for b in data)


def labelled(label: str, value: str, *, width: int = LABEL_WIDTH) -> None:
    """Writes `value` indented under a left-aligned `label` of `width`."""
    write_line(f"  {label:<{width}}{value}")


def hex_key(key: Sequence[int]) -> str:
    """Writes a byte key as hexadecimal digits."""
    # Each key symbol is a byte, so two hex digits each.
    return bytes(key).hex()


def table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    """Writes `rows` under `header`, each column as wide as its widest cell."""
    # Width per column = the longest cell, header included; every row
    # has one cell per header column.
    lines = (header, *rows)
    columns = range(len(header))
    widths = [max(len(line[i]) for line in lines) for i in columns]
    for line in lines:
        cells = (line[i].rjust(widths[i]) for i in columns)
        write_line("  " + "  ".join(cells).rstrip())
