"""Lecture: every derivation step: a field printed without its (x, z).

A field such as sigma_xx(x, z) prints as sigma_xx when it appears as a
value; under a derivative, or evaluated on an edge such as v_x(L, z), it
keeps its arguments, because there they say something. Display only:
the derivations compute with the full functions.
"""

from __future__ import annotations

import sympy as sp
from sympy.core.function import AppliedUndef

from app.derive.symbols import X, Z


def plain(item: sp.Basic) -> sp.Basic:
    """`item` with every f(x, z) outside a derivative printed as plain f."""
    if isinstance(item, sp.Equality):
        # rebuilt unevaluated, so an equation of two shown forms stays shown
        return sp.Eq(plain(item.lhs), plain(item.rhs), evaluate=False)
    derivatives = {d: sp.Dummy() for d in item.atoms(sp.Derivative)}
    hidden = item.xreplace(derivatives)
    fields = {
        f: sp.Symbol(f.func.__name__, real=True)
        for f in hidden.atoms(AppliedUndef)
        if f.args == (X, Z)
    }
    return hidden.xreplace(fields).xreplace({v: d for d, v in derivatives.items()})
