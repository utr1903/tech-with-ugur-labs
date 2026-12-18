"""Lecture step 3: integrating one field to the next, without a constant.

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


def _flip_negative_logs(expr: sp.Expr) -> sp.Expr:
    """Rewrites ln(arg) as ln(-arg) where arg is negative at x = 0.

    The two differ by the constant i*pi, which an antiderivative may drop.
    """
    flips = {
        log: sp.log(-log.args[0])
        for log in expr.atoms(sp.log)
        if log.args[0].subs(X, 0).is_negative is True
    }
    return expr.xreplace(flips)


def antiderivative(expr: sp.Expr) -> sp.Expr:
    """Integrates expr in x without a constant; the result is real.

    Raises SolveError if an imaginary unit or a logarithm of a negative
    argument survives, or if the result is not an antiderivative of expr.
    """
    result: sp.Expr = sp.integrate(expr, X)
    # The plain result of 1/(1 - alpha x/L) is ln(alpha x - L) plus an
    # imaginary constant; the manual integrator gives ln(1 - alpha x/L)
    # in simple cases and ln(alpha x - L) in others, which is flipped.
    if result.has(sp.I) or _has_negative_log(result):
        result = _flip_negative_logs(sp.integrate(expr, X, manual=True))
        # an antiderivative must differentiate back to the integrand
        if sp.simplify(sp.diff(result, X) - expr) != 0:
            raise SolveError(f"the real form of the integral of {expr} is wrong")
    if result.has(sp.I) or result.has(sp.Integral) or _has_negative_log(result):
        raise SolveError(f"the integral of {expr} is not a real closed form")
    return result
