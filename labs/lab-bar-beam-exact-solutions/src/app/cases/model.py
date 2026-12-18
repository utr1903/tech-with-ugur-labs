"""Lecture step 5: what a load case is.

A case names the structure, its supports, its load and the one number
the lecture reports first (the headline), so the catalogue, the
derivation printout and every later check read the same record.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy as sp

from app.solve.model import Condition


@dataclass(frozen=True)
class Case:
    """One load case: a structure, its supports and its load."""

    name: str  # the spec's CASE value
    title: str  # "Cantilever, tip force"
    structure: str  # "bar" | "beam"
    supports: tuple[str, str]  # of "fixed", "free", "clamped", "pinned", "roller"
    load: sp.Expr
    stiffness: sp.Expr  # EA, EA0*(1 - ALPHA*X/L) or EI
    conditions: tuple[Condition, ...]
    headline_field: str  # "u" | "w" | "V"
    headline_at: sp.Expr  # L or L/2
