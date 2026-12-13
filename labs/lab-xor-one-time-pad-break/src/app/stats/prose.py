"""Step 3 of the lecture, crib-dragging: text as the bytes eve measures.

Line breaks and runs of spaces carry no information about the language,
so every whitespace run becomes one space before any byte is counted.
"""

from __future__ import annotations


def to_prose(text: str) -> bytes:
    """Collapses whitespace runs to one space, strips the ends, encodes as UTF-8."""
    # str.split() with no argument splits on every whitespace run and
    # drops empty pieces, so joining with one space does all three jobs.
    return " ".join(text.split()).encode("utf-8")
