"""Lecture: shear locking, checked: Q4 locks exactly as predicted.

The tip deflection ratio zeta of a one-row Q4 cantilever in pure bending
must equal (1 - nu^2) / (1 + (1 - nu) r^2 / 2) to rounding (55). T3 is
printed beside it: stiffer still, and no closed form is claimed.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.checks.model import ROUNDING_LIMIT, CheckResult, record
from app.study.locking import CASE, LockingRow


def _ratio(row: LockingRow) -> str:
    """The row's r and n_x as printed."""
    return f"r = {row.ratio:g} (n_x = {row.elements})"


def check_locking(rows: Sequence[LockingRow]) -> tuple[CheckResult, ...]:
    """Check 7: a Q4 line per row against the formula, then a T3 line per row."""
    q4 = tuple(
        record(
            "locking",
            CASE,
            "q4",
            f"{row.elements}x1",
            f"|zeta - zeta predicted|, {_ratio(row)}",
            abs(row.q4 - row.predicted),
            limit=f"{ROUNDING_LIMIT:.0e}",
            passed=abs(row.q4 - row.predicted) <= ROUNDING_LIMIT,
        )
        for row in rows
    )
    t3 = tuple(
        record(
            "locking",
            CASE,
            "t3",
            f"{row.elements}x1",
            f"zeta, {_ratio(row)}",
            row.t3,
            limit="no closed form",
            passed=True,
            shown=f"{row.t3:.3f}",
            held_to_limit=False,
        )
        for row in rows
    )
    return q4 + t3
