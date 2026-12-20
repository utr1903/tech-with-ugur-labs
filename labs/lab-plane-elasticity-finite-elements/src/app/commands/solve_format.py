"""Lecture: assembly, supports, Cholesky: numbers and tables of one printed solve.

Plain aligned text: significant digits chosen by the step, columns
right-aligned to their widest cell.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from app.output import write_line

# k_e is printed in units of this many N/m, so its entries read as 3 digits.
K_SCALE = 1e9
# Metres to millimetres, Pa to MPa, N to kN.
TO_MM = 1e3
TO_MPA = 1e-6
TO_KN = 1e-3
# Most elements whose centroid stresses are printed.
MOST_STRESSES_SHOWN = 4


def sig(value: float, digits: int) -> str:
    """`value` with `digits` significant digits; a negative zero prints as 0."""
    if value == 0:
        value = 0.0
    return f"{value:.{digits}g}"


def write_table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    """Writes a table whose columns are right-aligned to their widest cell."""
    widths = [
        max(len(header[c]), *(len(row[c]) for row in rows)) for c in range(len(header))
    ]
    for line in (header, *rows):
        cells = zip(line, widths, strict=True)
        write_line("  " + "  ".join(f"{cell:>{width}}" for cell, width in cells))


def write_matrix(title: str, matrix: np.ndarray) -> None:
    """Writes `matrix` / 1e9 row by row with 3 significant digits."""
    write_line(title)
    for row in range(matrix.shape[0]):
        cells = [sig(matrix[row, c] / K_SCALE, 3) for c in range(matrix.shape[1])]
        write_line("  " + " ".join(f"{cell:>9}" for cell in cells))


def shown_elements(count: int) -> list[int]:
    """Up to four element numbers spread evenly over `count` elements."""
    step = max(1, count // MOST_STRESSES_SHOWN)
    return list(range(0, count, step))[:MOST_STRESSES_SHOWN]
