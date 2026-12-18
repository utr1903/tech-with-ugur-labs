"""Lecture step 4: integrating one field to the next, without a constant.

Every integration of the hand route goes through `antiderivative`, so
the result is always a real expression on 0 <= x < L.
"""

from __future__ import annotations

import sympy as sp

from app.errors import SolveError
from app.symbols import X


def _has_negative_log(expr: sp.Expr) -> bool:
    """True when a logarithm in expr has an argument that is negative at x = 0."""
    return any(log.args[0].subs(X, 0).is_negative is True for log in expr.atoms(sp.log))


def antiderivative(expr: sp.Expr) -> sp.Expr:
    """Integrates expr in x without a constant; the result is real.

    Raises SolveError if an imaginary unit survives.
    """
    result: sp.Expr = sp.integrate(expr, X)
    # The plain result of 1/(1 - alpha x/L) is ln(alpha x - L) plus an
    # imaginary constant; the manual integrator gives ln(1 - alpha x/L).
    if result.has(sp.I) or _has_negative_log(result):
        result = sp.integrate(expr, X, manual=True)
    if result.has(sp.I) or result.has(sp.Integral):
        raise SolveError(f"the integral of {expr} is not a real closed form")
    return result
