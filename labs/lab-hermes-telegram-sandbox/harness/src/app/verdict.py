"""One PASS/FAIL line per assertion an end-to-end check makes."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.errors import CheckFailedError
from app.output import write_line


@dataclass(frozen=True)
class Verdict:
    """One assertion's outcome, for checks that report every line before failing."""

    ok: bool
    label: str
    detail: str


def expect(condition: bool, label: str, *, detail: str) -> None:
    """Prints `PASS label (detail)`, or prints FAIL and raises CheckFailedError."""
    write_line(f"{'PASS' if condition else 'FAIL'}  {label} ({detail})")
    if not condition:
        raise CheckFailedError(f"{label}: {detail}")


def expect_all(verdicts: Iterable[Verdict]) -> None:
    """Prints every verdict, then raises CheckFailedError naming those that failed."""
    failed = []
    for verdict in verdicts:
        write_line(
            f"{'PASS' if verdict.ok else 'FAIL'}  {verdict.label} ({verdict.detail})"
        )
        if not verdict.ok:
            failed.append(verdict.label)
    if failed:
        raise CheckFailedError(f"failed: {', '.join(failed)}")
