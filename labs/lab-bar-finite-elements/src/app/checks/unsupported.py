"""Step 9 checked: K without supports is singular and `factor` refuses it.

A bar nothing holds can move as a whole, so K times the vector of ones is
zero and the Cholesky factorisation meets a pivot that is not positive.
"""

from __future__ import annotations

from app.cases import BarCase
from app.checks.measures import null_sum
from app.checks.model import ROUNDING_LIMIT, CheckResult, sci
from app.errors import NotPositiveDefiniteError
from app.numeric.assembly import assemble
from app.numeric.cholesky import factor
from app.numeric.mesh import uniform_mesh
from app.numeric.quadrature import rule_for

UNSUPPORTED_ELEMENTS = 2


def unsupported_record(case: BarCase) -> CheckResult:
    """K of 2 linear elements without supports is singular and `factor` refuses it."""
    mesh = uniform_mesh(case.length, UNSUPPORTED_ELEMENTS, 1)
    k, _ = assemble(mesh, case, rule_for(1, case.stiffness, case.load))
    ratio = null_sum(k)
    try:
        factor(k)
    except NotPositiveDefiniteError as err:
        outcome = f"factor refused it at column {err.column}"
        refused = True
    else:
        outcome = "factor did not refuse it"
        refused = False
    return CheckResult(
        check="solver",
        case=case.name,
        order=1,
        meshes=str(UNSUPPORTED_ELEMENTS),
        computed=f"largest |K 1| / max|K| without supports; {outcome}",
        value=ratio,
        shown=sci(ratio),
        limit=f"{ROUNDING_LIMIT:.0e}, refused",
        passed=refused and ratio <= ROUNDING_LIMIT,
    )
