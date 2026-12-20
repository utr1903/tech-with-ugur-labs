"""Lecture: the checks: what one line of `make check` is, and every limit it uses.

Each check turns a solved study into `CheckResult` records: what was
computed, the value, the limit and whether the value is inside it. The
limits live here, in one place, so a reader finds every tolerance of the
lab on one screen.
"""

from __future__ import annotations

from dataclasses import dataclass

# Every "exact to rounding" limit of the checks, relative: the solver, the
# notations, the patch, the energy bound, equilibrium, the locking ratio of
# Q4 and the link to part 1. Part 2's 1e-11 is too thin in 2D.
ROUNDING_LIMIT = 1e-10
# Rates: how far the last measured slope may sit from the theory.
SLOPE_TOLERANCE = 0.2


@dataclass(frozen=True)
class CheckResult:
    """One computed statement, the limit it is held to and whether it holds."""

    check: str  # the name of the check
    case: str
    element: str  # "t3" or "q4"; "" where no element is involved
    meshes: str  # "4x4", "2x2…16x16" or "L = 1 m": what the value is taken over
    computed: str  # what was computed, e.g. "largest |K1| / max|K|"
    value: float
    shown: str  # the value as printed
    limit: str  # the limit as printed
    passed: bool


def sci(value: float) -> str:
    """A value to two significant digits in scientific form."""
    return f"{value:.1e}"


def record(
    check: str,
    case: str,
    element: str,
    meshes: str,
    computed: str,
    value: float,
    *,
    limit: str,
    passed: bool,
    shown: str | None = None,
) -> CheckResult:
    """A record whose printed value is `sci(value)` unless `shown` is given."""
    return CheckResult(
        check=check,
        case=case,
        element=element,
        meshes=meshes,
        computed=computed,
        value=value,
        shown=sci(value) if shown is None else shown,
        limit=limit,
        passed=passed,
    )


def line_of(result: CheckResult) -> str:
    """The printed line: what was computed, its value and its limit."""
    where = ", ".join(p for p in (result.case, result.element, result.meshes) if p)
    text = (
        f"{result.check}: {where}: "
        f"{result.computed} = {result.shown} (limit {result.limit})"
    )
    return text if result.passed else f"{text}  (does not hold)"
