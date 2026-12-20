"""Lecture: convergence rates, checked: the measured rates of convergence against the
theory.

Where u is outside the element space the error must fall like l^p
(energy) and l^(p+1) (L2); where it is inside, the errors are rounding.
"""

from __future__ import annotations

from collections.abc import Callable

from app.checks.model import (
    ROUNDING_LIMIT,
    SLOPE_TOLERANCE,
    CheckResult,
    meshes_of,
    sci,
)
from app.errors import CheckError
from app.numeric.norms import Errors
from app.study.converge import Study, slope


def _rounding(study: Study, name: str, pick: Callable[[Errors], float]) -> CheckResult:
    """Contained case: the largest relative error over every mesh."""
    worst = max(pick(result.errors) for result in study.results)
    return CheckResult(
        check="rates",
        case=study.case.name,
        order=study.order,
        meshes=meshes_of(study),
        computed=f"largest relative {name} error; u is in the element space",
        value=worst,
        shown=sci(worst),
        limit=f"{ROUNDING_LIMIT:.0e}",
        passed=worst <= ROUNDING_LIMIT,
    )


def _slope(
    study: Study, name: str, pick: Callable[[Errors], float], theory: int
) -> CheckResult:
    """The slope of one error between the last two meshes of the study."""
    if len(study.results) < 2:
        raise CheckError("a slope needs two meshes")
    coarse, fine = study.results[-2], study.results[-1]
    found = slope(pick(coarse.errors), pick(fine.errors))
    return CheckResult(
        check="rates",
        case=study.case.name,
        order=study.order,
        meshes=meshes_of(study),
        computed=(
            f"slope of the {name} error, {coarse.elements} → {fine.elements} elements"
        ),
        value=found,
        shown=f"{found:.3f}",
        limit=f"theory {theory}, ±{SLOPE_TOLERANCE}",
        passed=abs(found - theory) <= SLOPE_TOLERANCE,
    )


def check_rates(study: Study) -> tuple[CheckResult, ...]:
    """Check 3: slopes in both norms, or rounding level for a contained case."""
    if study.contained:
        return (
            _rounding(study, "L2", lambda e: e.l2),
            _rounding(study, "energy", lambda e: e.energy),
        )
    p = study.order
    return (
        _slope(study, "L2", lambda e: e.l2, p + 1),
        _slope(study, "energy", lambda e: e.energy, p),
    )
