"""One PASS/FAIL line per assertion an end-to-end check makes."""

from __future__ import annotations

from app.errors import CheckFailedError
from app.output import write_line


def expect(condition: bool, label: str, *, detail: str) -> None:
    """Prints `PASS label (detail)`, or prints FAIL and raises CheckFailedError."""
    write_line(f"{'PASS' if condition else 'FAIL'}  {label} ({detail})")
    if not condition:
        raise CheckFailedError(f"{label}: {detail}")
