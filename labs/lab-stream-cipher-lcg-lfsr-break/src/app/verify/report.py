"""`make verify` and `make isolation`: one line per check and a summary.

`app check-isolation` prints a plain table, one line per wall; `app
verify` prints the same verdicts with their group in front, aligned in
columns so the README can show the table as it is.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.output import write_line
from app.verify.checks import Check

# The column titles of the verify table, in order.
_HEADER = ("group", "check", "result", "detail")


def _verdict(check: Check) -> str:
    """Names the outcome of one check."""
    return "PASS" if check.passed else "FAIL"


def _summary(checks: Sequence[Check]) -> int:
    """Writes "N of M checks passed" and returns the number that failed."""
    # The summary doubles as the verdict: all passed, or how many did not.
    passed = sum(check.passed for check in checks)
    write_line(f"{passed} of {len(checks)} checks passed")
    return len(checks) - passed


def write_table(checks: Sequence[Check]) -> int:
    """Writes one PASS/FAIL line per check and a summary; returns the failures."""
    # One line per check, so the reader can scan down the left edge for FAIL.
    for check in checks:
        write_line(f"{_verdict(check)}  {check.name}  {check.detail}")
    return _summary(checks)


def write_verdicts(checks: Sequence[Check]) -> int:
    """Writes a header, one aligned row per check, a summary; returns the failures."""
    rows = [_HEADER, *((c.group, c.name, _verdict(c), c.detail) for c in checks)]
    # Each column as wide as its widest cell; the detail is last and free.
    widths = [max(len(row[i]) for row in rows) for i in range(3)]
    for row in rows:
        cells = [cell.ljust(width) for cell, width in zip(row, widths, strict=False)]
        write_line("  ".join([*cells, row[3]]).rstrip())
    return _summary(checks)
