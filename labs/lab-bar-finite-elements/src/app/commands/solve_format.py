"""Lecture: assembly, supports and reactions, Cholesky: numbers in engineering form and
small matrices.

Engineering form keeps 4 significant digits and an exponent that is a
multiple of 3, so values of very different size line up and read as
milli, kilo or mega of their unit.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from app.output import write_line

# A matrix is printed only up to this many unknowns / elements.
MOST_UNKNOWNS_SHOWN = 8
MOST_ELEMENTS_SHOWN = 4


def eng(value: float) -> str:
    """`value` as a 4-digit mantissa times a power of ten that is a multiple of 3."""
    if value == 0.0:
        return "0"
    exponent = 3 * math.floor(math.floor(math.log10(abs(value))) / 3)
    mantissa = value / 10**exponent
    # Rounding to 4 digits can reach 1000 (for example 999.96): carry it over.
    if abs(float(f"{mantissa:.4g}")) >= 1000:
        exponent += 3
        mantissa = value / 10**exponent
    return f"{mantissa:.4g}e{exponent:+03d}"


def write_matrix(title: str, matrix: np.ndarray, *, scale: float) -> None:
    """Writes `matrix` times `scale` row by row in engineering form."""
    write_line(title)
    if matrix.shape[0] == 0:
        write_line("  (no unknowns)")
    for row in range(matrix.shape[0]):
        cells = [
            eng(float(matrix[row, column]) * scale) for column in range(matrix.shape[1])
        ]
        write_line("  " + "  ".join(f"{cell:>10}" for cell in cells))


def write_skipped(title: str, matrix: np.ndarray) -> None:
    """Says that a matrix is too large to print and how many entries it has."""
    entries = matrix.shape[0] * matrix.shape[1]
    write_line(
        f"{title}: not printed, {entries} entries (shown up to "
        f"{MOST_UNKNOWNS_SHOWN} unknowns)"
    )


def write_table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    """Writes a table whose columns are right-aligned to their widest cell."""
    widths = [
        max(len(header[column]), *(len(row[column]) for row in rows))
        for column in range(len(header))
    ]
    write_line(
        "  " + "  ".join(f"{h:>{w}}" for h, w in zip(header, widths, strict=True))
    )
    for row in rows:
        write_line(
            "  " + "  ".join(f"{c:>{w}}" for c, w in zip(row, widths, strict=True))
        )
