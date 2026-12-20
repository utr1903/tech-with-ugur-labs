"""Lecture: the checks: what one line of `make check` is, and every limit it uses.

Each check turns a solved study into `CheckResult` records: what was
computed, the value, the limit and whether the value is inside it. The
limits live here, in one place, so a reader finds every tolerance of the
lab on one screen.
"""

from __future__ import annotations

from dataclasses import dataclass

# Every "exact to rounding" limit of the checks.
ROUNDING_LIMIT = 1e-11


@dataclass(frozen=True)
class CheckResult:
    """One computed statement, the limit it is held to and whether it holds."""

    check: str  # the name of the check
    case: str
    element: str  # "t3" or "q4"
    meshes: str  # "4x4" or "2x2…16x16": the meshes the value is taken over
    computed: str  # what was computed, e.g. "largest |K1| / max|K|"
    value: float
    shown: str  # the value as printed
    limit: str  # the limit as printed
    passed: bool


def sci(value: float) -> str:
    """A value to two significant digits in scientific form."""
    return f"{value:.1e}"


def line_of(result: CheckResult) -> str:
    """The printed line: what was computed, its value and its limit."""
    text = (
        f"{result.check}: {result.case}, {result.element}, {result.meshes}: "
        f"{result.computed} = {result.shown} (limit {result.limit})"
    )
    return text if result.passed else f"{text}  (does not hold)"
