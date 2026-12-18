"""Lecture step 6, the statics check: the end forces balance the load.

Integrating V' = -q and M' = V over the whole member gives two identities
between the end values of the internal forces and the applied load. They
follow from (5) and (6) alone, so they hold whatever the integration
constants: this is the global balance of the end forces against the load,
and it cannot see a wrong split of the reactions in a statically
indeterminate member. The boundary residuals and the textbook reaction
lines check that split.
"""

from __future__ import annotations

from app.cases.model import Case
from app.cases.reactions import applied_force, applied_moment
from app.checks.model import CheckLine, exact_line
from app.solve.model import Solution
from app.symbols import L, X

# What the line can claim: the whole member's balance, not each reaction.
_GLOBAL = "(global balance)"


def check_statics(case: Case, solution: Solution) -> tuple[CheckLine, ...]:
    """End values of N, or of V and M, against the applied load, exactly."""
    force = applied_force(case)
    fields = solution.fields
    if solution.theory == "bar":
        n = fields["N"]
        # N(L) - N(0) + integral of q = 0, from N' = -q
        balance = n.subs(X, L) - n.subs(X, 0) + force
        detail = f"N(L) - N(0) + ∫q dx {_GLOBAL}"
        return (exact_line("statics", detail, balance),)
    v, m = fields["V"], fields["M"]
    # V(L) - V(0) + integral of q = 0, from V' = -q
    forces = v.subs(X, L) - v.subs(X, 0) + force
    # M(L) - M(0) - L V(L) - integral of x q = 0, from M' = V and V' = -q
    moments = m.subs(X, L) - m.subs(X, 0) - L * v.subs(X, L) - applied_moment(case)
    return (
        exact_line("statics", f"V(L) - V(0) + ∫q dx {_GLOBAL}", forces),
        exact_line("statics", f"M(L) - M(0) - L V(L) - ∫x q dx {_GLOBAL}", moments),
    )
