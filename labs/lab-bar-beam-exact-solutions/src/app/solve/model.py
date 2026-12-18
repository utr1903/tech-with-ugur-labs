"""Lecture step 3: what a solved load case is made of.

Holds the containers the solvers return and later steps (checks, the
answer key, figures) read: the boundary conditions, one recorded step
per line of the hand derivation, and the solution itself.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import sympy as sp

# The two beam theories, in the order every step lists them.
BEAM_THEORIES = ("euler-bernoulli", "timoshenko")
# Both solvers title their last step this way; the printers look for it
# to show the final fields in handbook form.
FIELDS_TITLE = "Put the constants into the fields"


@dataclass(frozen=True)
class Condition:
    """One boundary condition: field(at) = value."""

    field: str  # "u" | "N" | "w" | "phi" | "M" | "V"
    at: sp.Expr  # 0 or L
    value: sp.Expr  # usually 0; P for a tip force


@dataclass(frozen=True)
class Step:
    """One line of the hand derivation: a title and the equations it shows."""

    title: str  # "Integrate the load to the shear force"
    equations: tuple[sp.Eq, ...]


@dataclass(frozen=True)
class Solution:
    """A solved load case with every step that led to it."""

    case: str
    theory: str  # "bar" | "euler-bernoulli" | "timoshenko"
    load: sp.Expr
    conditions: tuple[Condition, ...]
    fields: Mapping[str, sp.Expr]  # keys ("u", "N") or ("w", "phi", "M", "V")
    steps: tuple[Step, ...]
