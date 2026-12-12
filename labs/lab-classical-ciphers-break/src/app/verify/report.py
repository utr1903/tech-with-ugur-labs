"""`make verify` and `make isolation`: one line per check and a summary.

Used by `app verify` and `app check-isolation`, so both read alike.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.output import write_line
from app.verify.checks import Check


def write_table(checks: Sequence[Check]) -> int:
    """Writes one PASS/FAIL line per check and a summary; returns the failures."""
    # One line per check, so the reader can scan down the left edge for FAIL.
    for check in checks:
        verdict = "PASS" if check.passed else "FAIL"
        write_line(f"{verdict}  {check.name}  {check.detail}")
    # The summary doubles as the verdict: all passed, or how many did not.
    passed = sum(check.passed for check in checks)
    write_line(f"{passed} of {len(checks)} checks passed")
    return len(checks) - passed
