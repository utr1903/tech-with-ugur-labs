"""Lecture: exact nodes and the force, checked: the nodal values are exact for a
constant EA.

For constant EA the element space contains the unit-force response Gamma_i
of every element-end node, so u_h is exact there; the middle nodes of
quadratic elements are exact here for another reason (MATHS.md, "Exact middle
nodes"). For the taper neither holds, and the error stays visible.
"""

from __future__ import annotations

from app.checks.model import (
    NODES_TAPER_FLOOR,
    ROUNDING_LIMIT,
    CheckResult,
    meshes_of,
    sci,
)
from app.study.converge import Study


def check_nodes(study: Study) -> tuple[CheckResult, ...]:
    """Check 4: nodal error at rounding for constant EA, above a floor for the taper."""
    nodal = [result.errors.nodal for result in study.results]
    constant = study.case.stiffness.degree == 0
    if constant:
        value, computed = max(nodal), "largest |u - u_h| at the nodes / max|u|"
        limit, passed = f"{ROUNDING_LIMIT:.0e}", value <= ROUNDING_LIMIT
    else:
        value = min(nodal)
        computed = "smallest |u - u_h| at the nodes / max|u|, EA varies"
        limit, passed = f"> {NODES_TAPER_FLOOR:.0e}", value >= NODES_TAPER_FLOOR
    return (
        CheckResult(
            check="exact nodes",
            case=study.case.name,
            order=study.order,
            meshes=meshes_of(study),
            computed=computed,
            value=value,
            shown=sci(value),
            limit=limit,
            passed=passed,
        ),
    )
