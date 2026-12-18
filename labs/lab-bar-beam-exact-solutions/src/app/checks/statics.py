"""Lecture step 6, check 4a: the internal forces balance the load.

Integrating V' = -q and M' = V over the whole member gives two identities
between the end values of the internal forces and the applied load; they
hold for any correct solution whatever the supports.
"""

from __future__ import annotations

from app.cases.model import Case
from app.cases.reactions import applied_force, applied_moment, reactions
from app.checks.model import CheckLine, exact_line
from app.solve.model import Solution
from app.symbols import L, X


def check_statics(case: Case, solution: Solution) -> tuple[CheckLine, ...]:
    """End values of N, or of V and M, against the applied load, exactly."""
    named = ", ".join(r.name for r in reactions(case, solution))
    force = applied_force(case)
    fields = solution.fields
    if solution.theory == "bar":
        n = fields["N"]
        # N(L) - N(0) + integral of q = 0, from N' = -q
        balance = n.subs(X, L) - n.subs(X, 0) + force
        detail = f"N(L) - N(0) + ∫q dx (reactions {named})"
        return (exact_line("statics", detail, balance),)
    v, m = fields["V"], fields["M"]
    # V(L) - V(0) + integral of q = 0, from V' = -q
    forces = v.subs(X, L) - v.subs(X, 0) + force
    # M(L) - M(0) - L V(L) - integral of x q = 0, from M' = V and V' = -q
    moments = m.subs(X, L) - m.subs(X, 0) - L * v.subs(X, L) - applied_moment(case)
    return (
        exact_line("statics", f"V(L) - V(0) + ∫q dx (reactions {named})", forces),
        exact_line(
            "statics", f"M(L) - M(0) - L V(L) - ∫x q dx (reactions {named})", moments
        ),
    )
