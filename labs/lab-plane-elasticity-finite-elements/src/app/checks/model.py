"""Lecture: the checks: what one line of `make check` is, and every limit it uses.

Each check turns a solved study into `CheckResult` records: what was
computed, the value, the limit and whether the value is inside it. The
limits live here, in one place, so a reader finds every tolerance of the
lab on one screen.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from app.numeric.solve import FeSolution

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
    # False for a line printed beside the others without a limit to hold:
    # it is not counted and cannot fail `make check`.
    held_to_limit: bool = True


def largest(values: np.ndarray) -> float:
    """The largest absolute entry; 0 for an empty array."""
    return float(abs(values).max()) if values.size else 0.0


def mesh_name(solution: FeSolution) -> str:
    """`4x4` for a cantilever grid; `fixed` for the patch."""
    mesh = solution.problem.mesh
    if not mesh.sides:
        return "fixed mesh"
    return f"{len(mesh.sides['top'])}x{len(mesh.sides['root'])}"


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
    held_to_limit: bool = True,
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
        held_to_limit=held_to_limit,
    )


def line_of(result: CheckResult) -> str:
    """The printed line: what was computed, its value and its limit."""
    where = ", ".join(p for p in (result.case, result.element, result.meshes) if p)
    limit = (
        f"limit {result.limit}" if result.held_to_limit else f"no limit: {result.limit}"
    )
    text = f"{result.check}: {where}: {result.computed} = {result.shown} ({limit})"
    return text if result.passed else f"{text}  (does not hold)"


def held_count(results: Sequence[CheckResult]) -> tuple[int, int]:
    """How many lines held to a limit hold it, out of how many there are."""
    limited = [r for r in results if r.held_to_limit]
    return sum(r.passed for r in limited), len(limited)


def summary_of(results: Sequence[CheckResult]) -> str:
    """The closing line: the lines that hold their limit, then those without one."""
    held, limited = held_count(results)
    free = [r for r in results if not r.held_to_limit]
    text = f"{held} of {limited} checks hold their limit"
    if not free:
        return text
    names = ", ".join(dict.fromkeys(r.check for r in free))
    lines = "line" if len(free) == 1 else "lines"
    return f"{text}; {len(free)} {names} {lines} printed without a limit"
