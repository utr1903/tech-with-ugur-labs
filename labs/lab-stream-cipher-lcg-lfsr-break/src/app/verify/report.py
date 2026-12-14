"""`make verify`: one row per comparison, a small table per target, the totals.

The verifier holds the truth and Eve's findings side by side. Every
comparison it makes is a `Check` that carries both values, already
written as short text, so the reader sees what was compared and not only
whether it matched. Nothing here decides anything: the rows say yes or
no, and the totals count them.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.output import write_line

# The column titles of each target's table, in order.
_HEADER = ("check", "expected", "found", "match")


@dataclass(frozen=True)
class Check:
    """One comparison: the true value next to Eve's, both as short text."""

    target: str
    name: str
    expected: str
    found: str
    passed: bool


@dataclass(frozen=True)
class TargetResult:
    """Every comparison made for one target, plus lines that explain them."""

    target: str
    checks: tuple[Check, ...]
    notes: tuple[str, ...]  # computed sentences printed under the table
    ran: bool  # False: no findings file, so nothing was compared


@dataclass(frozen=True)
class VerifyReport:
    """The results of every target, in lecture order."""

    results: tuple[TargetResult, ...]

    @property
    def checks(self) -> tuple[Check, ...]:
        """Every check of every target that ran."""
        return tuple(check for result in self.results for check in result.checks)

    @property
    def passed(self) -> int:
        """How many checks matched."""
        return sum(check.passed for check in self.checks)

    @property
    def not_run(self) -> tuple[str, ...]:
        """The targets that had no findings file."""
        return tuple(result.target for result in self.results if not result.ran)

    @property
    def ran(self) -> bool:
        """Whether any target had findings to compare."""
        return any(result.ran for result in self.results)

    @property
    def all_matched(self) -> bool:
        """True only if something was compared and every comparison matched."""
        # An empty comparison is not a match: nothing was shown to agree.
        return self.ran and self.passed == len(self.checks)


def not_run(target: str) -> TargetResult:
    """The result of a target whose break has left no findings file yet."""
    return TargetResult(target, (), (), ran=False)


def stale_hint(target: str, step: str) -> str:
    """The line printed when a target's findings look older than the truth."""
    # `make keys` clears the findings, so only a later send or seal (`step`)
    # can leave a finding behind the truth.
    return (
        f"these findings may be from before the last {step}; "
        f"run make break-{target} again"
    )


def _row(check: Check) -> tuple[str, str, str, str]:
    """The four cells of one check."""
    return (check.name, check.expected, check.found, "yes" if check.passed else "no")


def _table(checks: Sequence[Check]) -> None:
    """Writes the header and one row per check, every column aligned."""
    rows = [_HEADER, *(_row(check) for check in checks)]
    # Each column is as wide as its widest cell; the last one is free.
    widths = [max(len(row[i]) for row in rows) for i in range(len(_HEADER) - 1)]
    for row in rows:
        cells = [cell.ljust(width) for cell, width in zip(row, widths, strict=False)]
        write_line("  " + "  ".join([*cells, row[-1]]))


def write_report(report: VerifyReport) -> None:
    """Writes each target's table or "not run" line, then the totals."""
    for result in report.results:
        # A target without findings has nothing to compare: one line
        # naming the step that writes them.
        if not result.ran:
            write_line(f"{result.target}: not run (make break-{result.target})")
            continue
        write_line(result.target)
        _table(result.checks)
        for note in result.notes:
            write_line(f"  {note}")
    skipped = ", ".join(report.not_run) or "none"
    write_line(
        f"checks passed: {report.passed} of {len(report.checks)}; "
        f"targets not run: {skipped}"
    )
