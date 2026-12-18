"""Lecture steps 2 and 4: the six beam cases (each solved in both theories).

Clamped: w = 0, phi = 0. Pinned or roller: w = 0, M = 0.
Free: M = 0 and V = 0 or P.
"""

from __future__ import annotations

import sympy as sp

from app.cases.model import Case
from app.solve.model import Condition
from app.symbols import EI, L, P, Q, X

ZERO = sp.S.Zero
_CLAMPED_AT_0 = (Condition("w", ZERO, ZERO), Condition("phi", ZERO, ZERO))
_CLAMPED_AT_L = (Condition("w", L, ZERO), Condition("phi", L, ZERO))
_PINNED_AT_0 = (Condition("w", ZERO, ZERO), Condition("M", ZERO, ZERO))
_ROLLER_AT_L = (Condition("w", L, ZERO), Condition("M", L, ZERO))


def _cantilever(name: str, title: str, load: sp.Expr, tip: sp.Expr) -> Case:
    """A cantilever clamped at 0, free at L with M(L) = 0 and V(L) = tip."""
    return Case(
        name=name,
        title=title,
        structure="beam",
        supports=("clamped", "free"),
        load=load,
        stiffness=EI,
        conditions=(*_CLAMPED_AT_0, Condition("M", L, ZERO), Condition("V", L, tip)),
        headline_field="w",
        headline_at=L,
    )


def _spanning(
    name: str,
    title: str,
    supports: tuple[str, str],
    load: sp.Expr,
    conditions: tuple[Condition, ...],
    *,
    headline: tuple[str, sp.Expr] = ("w", L / 2),
) -> Case:
    """A beam supported at both ends; the headline defaults to w(L/2)."""
    return Case(
        name=name,
        title=title,
        structure="beam",
        supports=supports,
        load=load,
        stiffness=EI,
        conditions=conditions,
        headline_field=headline[0],
        headline_at=headline[1],
    )


BEAM_CASES = (
    _cantilever("beam-cantilever-tip-force", "Cantilever, tip force", ZERO, P),
    _cantilever("beam-cantilever-uniform", "Cantilever, uniform load", Q, ZERO),
    _spanning(
        "beam-simple-uniform",
        "Simply supported beam, uniform load",
        ("pinned", "roller"),
        Q,
        (*_PINNED_AT_0, *_ROLLER_AT_L),
    ),
    _spanning(
        "beam-simple-midspan-force",
        "Simply supported beam, force at midspan",
        ("pinned", "roller"),
        P * sp.SingularityFunction(X, L / 2, -1),  # P <x - L/2>^-1
        (*_PINNED_AT_0, *_ROLLER_AT_L),
    ),
    _spanning(
        "beam-fixed-fixed-uniform",
        "Beam clamped at both ends, uniform load",
        ("clamped", "clamped"),
        Q,
        (*_CLAMPED_AT_0, *_CLAMPED_AT_L),
    ),
    _spanning(
        "beam-propped-uniform",
        "Propped cantilever, uniform load",
        ("clamped", "roller"),
        Q,
        (*_CLAMPED_AT_0, *_ROLLER_AT_L),
        headline=("V", L),  # V(L) = -R_L, the prop's reaction
    ),
)
