"""Lecture step 6, the textbook check: the answer sheet, typed by hand.

Formulas from the textbook tables, written down without running the
solver. This module imports only SymPy and the shared symbols, so the
solver cannot leak into the sheet it is judged against.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import sympy as sp

from app.symbols import ALPHA, EA, EA0, EI, KGA, Q0, L, P, Q, X


@dataclass(frozen=True)
class Entry:
    """One handbook statement about one field of one solution."""

    quantity: str  # "w(x)", "w(L)", "R_L"
    field: str
    at: sp.Expr | None  # None compares the whole curve
    formula: sp.Expr
    valid_until: sp.Expr | None = None  # curve holds up to this x (default L)
    valid_from: sp.Expr | None = None  # and from this x (default 0)


def _curve(quantity: str, field: str, formula: sp.Expr) -> Entry:
    """A whole curve over the member."""
    return Entry(quantity, field, None, formula)


def _point(quantity: str, field: str, at: sp.Expr, formula: sp.Expr) -> Entry:
    """A single value of a field."""
    return Entry(quantity, field, at, formula)


_HALF = L / 2

# Bars: u(x) and N(x), with the end values from the table
_BARS: dict[str, tuple[Entry, ...]] = {
    "bar-tip-force": (
        _curve("u(x)", "u", P * X / EA),
        _curve("N(x)", "N", P),
        _point("u(L)", "u", L, P * L / EA),
    ),
    "bar-own-weight": (
        _curve("u(x)", "u", Q * (L * X - X**2 / 2) / EA),
        _curve("N(x)", "N", Q * (L - X)),
        _point("u(L)", "u", L, Q * L**2 / (2 * EA)),
    ),
    "bar-fixed-fixed-ramp": (
        _curve("u(x)", "u", Q0 * X * (L**2 - X**2) / (6 * EA * L)),
        _curve("N(x)", "N", Q0 * L / 6 - Q0 * X**2 / (2 * L)),  # N(0) - integral of q
        _point("N(0)", "N", sp.S.Zero, Q0 * L / 6),
        _point("N(L)", "N", L, -Q0 * L / 3),
    ),
    "bar-taper-tip-force": (
        _curve("u(x)", "u", -(P * L / (EA0 * ALPHA)) * sp.log(1 - ALPHA * X / L)),
        _curve("N(x)", "N", P),
    ),
}

# Euler-Bernoulli deflection curves, and where each one stops holding
_EB_CURVES: dict[str, sp.Expr] = {
    "beam-cantilever-tip-force": P * X**2 * (3 * L - X) / (6 * EI),
    "beam-cantilever-uniform": Q * X**2 * (6 * L**2 - 4 * L * X + X**2) / (24 * EI),
    "beam-simple-uniform": Q * X * (L**3 - 2 * L * X**2 + X**3) / (24 * EI),
    "beam-simple-midspan-force": P * X * (3 * L**2 - 4 * X**2) / (48 * EI),
    "beam-fixed-fixed-uniform": Q * X**2 * (L - X) ** 2 / (24 * EI),
    "beam-propped-uniform": Q * X**2 * (L - X) * (3 * L - 2 * X) / (48 * EI),
}
_EB_VALID_UNTIL: dict[str, sp.Expr] = {"beam-simple-midspan-force": _HALF}

# Shear terms added to the curve in Timoshenko theory (five cases)
_SHEAR_TERMS: dict[str, sp.Expr] = {
    "beam-cantilever-tip-force": P * X / KGA,
    "beam-cantilever-uniform": Q * (L * X - X**2 / 2) / KGA,
    "beam-simple-uniform": Q * X * (L - X) / (2 * KGA),
    "beam-simple-midspan-force": P * X / (2 * KGA),
    "beam-fixed-fixed-uniform": Q * X * (L - X) / (2 * KGA),
}

# Largest deflection from the case table: (quantity, at, bending, shear)
_MAX_DEFLECTION: dict[str, tuple[str, sp.Expr, sp.Expr, sp.Expr]] = {
    "beam-cantilever-tip-force": ("w(L)", L, P * L**3 / (3 * EI), P * L / KGA),
    "beam-cantilever-uniform": ("w(L)", L, Q * L**4 / (8 * EI), Q * L**2 / (2 * KGA)),
    "beam-simple-uniform": (
        "w(L/2)",
        _HALF,
        5 * Q * L**4 / (384 * EI),
        Q * L**2 / (8 * KGA),
    ),
    "beam-simple-midspan-force": (
        "w(L/2)",
        _HALF,
        P * L**3 / (48 * EI),
        P * L / (4 * KGA),
    ),
    "beam-fixed-fixed-uniform": (
        "w(L/2)",
        _HALF,
        Q * L**4 / (384 * EI),
        Q * L**2 / (8 * KGA),
    ),
}

_OMEGA = EI / (KGA * L**2)  # shear flexibility relative to bending
# R_L = (3 q L / 8) (1 + 4 Omega) / (1 + 3 Omega) for the propped beam
_PROPPED_REACTION_T = 3 * Q * L / 8 * (1 + 4 * _OMEGA) / (1 + 3 * _OMEGA)


def _beam_entries(case: str, theory: str) -> tuple[Entry, ...]:
    """The entries of one beam case in one theory."""
    timoshenko = theory == "timoshenko"
    propped = case == "beam-propped-uniform"
    entries: list[Entry] = []
    if not (propped and timoshenko):  # its Timoshenko curve has no short form
        shear = _SHEAR_TERMS[case] if timoshenko else sp.S.Zero
        curve = _EB_CURVES[case] + shear
        until = _EB_VALID_UNTIL.get(case)
        entries.append(Entry("w(x)", "w", None, curve, until))
        if until is not None:
            # symmetric about L/2: w(x) = w(L - x) on the right half
            mirrored = curve.subs(X, L - X)
            entries.append(Entry("w(x)", "w", None, mirrored, L, until))
    if case in _MAX_DEFLECTION:
        quantity, at, bending, shear_part = _MAX_DEFLECTION[case]
        total = bending + (shear_part if timoshenko else 0)
        entries.append(_point(quantity, "w", at, total))
    if propped:
        # R_L = -V(L), so the entry sits on V with the sign flipped
        reaction = _PROPPED_REACTION_T if timoshenko else 3 * Q * L / 8
        entries.append(_point("R_L", "V", L, -reaction))
        if timoshenko:
            # superposition of two cantilevers at x = L/2: the load q down
            # (17 q L^4 / 384 EI + 3 q L^2 / 8 kGA) and R_L up at the tip
            # (R_L (5 L^3 / 48 EI + L / 2 kGA))
            by_load = 17 * Q * L**4 / (384 * EI) + 3 * Q * L**2 / (8 * KGA)
            by_prop = reaction * (5 * L**3 / (48 * EI) + L / (2 * KGA))
            entries.append(_point("w(L/2)", "w", _HALF, by_load - by_prop))
    return tuple(entries)


HANDBOOK: Mapping[tuple[str, str], tuple[Entry, ...]] = {
    **{(case, "bar"): entries for case, entries in _BARS.items()},
    **{
        (case, theory): _beam_entries(case, theory)
        for case in _EB_CURVES
        for theory in ("euler-bernoulli", "timoshenko")
    },
}
