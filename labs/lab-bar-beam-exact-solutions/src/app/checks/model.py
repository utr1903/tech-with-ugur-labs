"""Lecture step 6: what one line of check output is.

Every check returns `CheckLine` records, so `make check` prints the same
shape for all of them and a failed line says what was computed.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy as sp


@dataclass(frozen=True)
class CheckLine:
    """One computed statement and whether it holds."""

    # "residual" | "textbook" | "statics" | "limit" | "solve_bvp" | "sympy Beam"
    check: str
    detail: str  # what was computed, e.g. "(EI w'')'' - q"
    value: str  # "0" or "6.3e-10 (limit 1e-06)"
    passed: bool
    measure: float | None = None  # the number behind `value`, when it has one


def exact_line(check: str, detail: str, expression: sp.Expr) -> CheckLine:
    """Simplifies the expression; the line passes when it is exactly 0."""
    remainder = sp.simplify(expression)
    return CheckLine(
        check=check,
        detail=detail,
        value="0" if remainder == 0 else str(remainder),
        passed=remainder == 0,
    )
