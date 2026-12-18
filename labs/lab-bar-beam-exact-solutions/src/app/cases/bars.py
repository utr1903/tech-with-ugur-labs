"""Lecture step 5: the four bar cases.

Fixed end: u(0) = 0. Free end: N(L) = 0 or P. Fixed-fixed: u(0) = u(L) = 0.
"""

from __future__ import annotations

import sympy as sp

from app.cases.model import Case
from app.solve.model import Condition
from app.symbols import ALPHA, EA, EA0, Q0, L, P, Q, X

# The hanging bar whose load is its own weight; the numerical checks look it up
OWN_WEIGHT_CASE = "bar-own-weight"
ZERO = sp.S.Zero
_FIXED_AT_0 = Condition("u", ZERO, ZERO)  # u(0) = 0

BAR_CASES = (
    Case(
        name="bar-tip-force",
        title="Bar, tip force",
        structure="bar",
        supports=("fixed", "free"),
        load=ZERO,
        stiffness=EA,
        conditions=(_FIXED_AT_0, Condition("N", L, P)),  # N(L) = P
        headline_field="u",
        headline_at=L,
    ),
    Case(
        name=OWN_WEIGHT_CASE,
        title="Bar, own weight",
        structure="bar",
        supports=("fixed", "free"),
        load=Q,
        stiffness=EA,
        conditions=(_FIXED_AT_0, Condition("N", L, ZERO)),  # N(L) = 0
        headline_field="u",
        headline_at=L,
    ),
    Case(
        name="bar-fixed-fixed-ramp",
        title="Bar fixed at both ends, linearly rising load",
        structure="bar",
        supports=("fixed", "fixed"),
        load=Q0 * X / L,  # q = q_0 x / L
        stiffness=EA,
        conditions=(_FIXED_AT_0, Condition("u", L, ZERO)),
        headline_field="N",
        headline_at=ZERO,
    ),
    Case(
        name="bar-taper-tip-force",
        title="Tapered bar, tip force",
        structure="bar",
        supports=("fixed", "free"),
        load=ZERO,
        stiffness=EA0 * (1 - ALPHA * X / L),  # EA(x) = EA_0 (1 - alpha x / L)
        conditions=(_FIXED_AT_0, Condition("N", L, P)),
        headline_field="u",
        headline_at=L,
    ),
)
