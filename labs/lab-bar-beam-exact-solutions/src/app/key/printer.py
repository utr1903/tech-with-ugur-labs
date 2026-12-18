"""Lecture step 9: one SymPy expression as one Python expression.

The answer key must run without SymPy, so a solved field is simplified,
its Macaulay brackets become conditional expressions, and SymPy's Python
printer writes it with `math` functions and plain operators only.
"""

from __future__ import annotations

from collections.abc import Iterable
from functools import cache

import sympy as sp

from app.errors import ExportError
from app.symbols import KEY_NAMES, X

# The key's own spelling of every symbol, as plain symbols the printer
# writes verbatim (kGA, EA0, q0 instead of κGA, EA_0, q_0).
_RENAMED = {symbol: sp.Symbol(name) for symbol, name in KEY_NAMES.items()}


def ordered(names: Iterable[str]) -> tuple[str, ...]:
    """`names` once each, case-blind, so kGA sorts among the capitals."""
    return tuple(sorted(set(names), key=lambda name: (name.lower(), name)))


def parameter_names(expr: sp.Expr) -> tuple[str, ...]:
    """The key names of the symbols `expr` needs besides x, sorted."""
    names: list[str] = []
    for symbol in expr.free_symbols:
        if symbol == X:
            continue
        if symbol not in KEY_NAMES:
            raise ExportError(f"the symbol {symbol} has no name in the answer key")
        names.append(KEY_NAMES[symbol])
    return ordered(names)


@cache
def expression_source(expr: sp.Expr) -> str:
    """A Python expression for `expr` in x and the parameters, using math only."""
    parameter_names(expr)  # fails loudly on a symbol the key cannot spell
    # <x - a>^0 and the like become `value if x >= a else 0`; at x = a
    # the bracket counts as switched on, so V takes its right-hand value.
    piecewise = sp.simplify(expr).xreplace(_RENAMED).rewrite(sp.Piecewise)
    return str(sp.pycode(piecewise))
