"""Lecture step 4: the handbook form of a result, for display only.

SymPy's `factor` leaves `-(-3*L + x)`; handbooks write `(3*L - x)`.
`tidy` flips each factor to be positive at x = 0 and never changes
the value.
"""

from __future__ import annotations

import sympy as sp

from app.symbols import X


def _oriented(poly: sp.Expr) -> sp.Expr:
    """Factors poly and flips every factor in x that is negative at x = 0."""
    coeff, factors = sp.factor_list(poly)
    result = coeff
    for base, power in factors:
        if base.has(X) and base.subs(X, 0).could_extract_minus_sign():
            base = -base
            result = result * (-1) ** power
        result = result * base**power
    return result


def tidy(expr: sp.Expr) -> sp.Expr:
    """Rewrites a rational expression as numerator over denominator, oriented.

    Expressions that are not rational in x (a logarithm, for example), or
    that cannot be factored, are returned unchanged.
    """
    if not expr.is_rational_function(X):
        return expr
    numerator, denominator = sp.fraction(sp.together(expr))
    try:
        return _oriented(numerator) / _oriented(denominator)
    except sp.PolificationFailed:
        # a constant such as sqrt(L) cannot be factored as a polynomial
        return expr
