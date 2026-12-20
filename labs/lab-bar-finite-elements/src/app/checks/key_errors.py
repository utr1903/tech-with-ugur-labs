"""Lecture: the checks, against the answer key from part 1: u_h and N_h.

The largest error over 11 sample points per element must fall at every
refinement (or already sit at rounding level) and end below a limit.
"""

from __future__ import annotations

from collections.abc import Callable

from app.checks.model import (
    KEY_N_LIMIT,
    KEY_U_LIMIT,
    ROUNDING_LIMIT,
    CheckResult,
    meshes_of,
    sci,
)
from app.numeric.norms import SAMPLES_PER_ELEMENT, Errors
from app.study.converge import Study


def _field(
    study: Study, name: str, pick: Callable[[Errors], float], limit: float
) -> CheckResult:
    """One field: the last mesh's error, and whether the errors fell on the way."""
    errors = [pick(result.errors) for result in study.results]
    last = errors[-1]
    rises = [
        (coarse.elements, fine.elements)
        for coarse, fine, c, f in zip(
            study.results, study.results[1:], errors, errors[1:], strict=False
        )
        if f >= c and f > ROUNDING_LIMIT
    ]
    computed = (
        f"largest relative error of {name} at {SAMPLES_PER_ELEMENT} points per "
        f"element, on {study.results[-1].elements} elements"
    )
    if rises:
        computed += f"; it does not fall from {rises[0][0]} to {rises[0][1]} elements"
    return CheckResult(
        check="answer key",
        case=study.case.name,
        order=study.order,
        meshes=meshes_of(study),
        computed=computed,
        value=last,
        shown=sci(last),
        limit=(
            f"< {limit:.0e}, falling at every refinement unless <= {ROUNDING_LIMIT:.0e}"
        ),
        passed=not rises and last < limit,
    )


def check_key(study: Study) -> tuple[CheckResult, ...]:
    """Check 2: the displacement and the normal force against the key."""
    return (
        _field(study, "u_h", lambda e: e.u_max, KEY_U_LIMIT),
        _field(study, "N_h", lambda e: e.n_max, KEY_N_LIMIT[study.order]),
    )
