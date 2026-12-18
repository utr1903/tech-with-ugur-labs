"""Lecture step 5: do the two theories give the same V and M?

For a statically determinate beam the forces follow from equilibrium
alone, so shear deformation cannot change them. A statically
indeterminate beam needs the deflections to fix its reactions, so there
the theories can differ.
"""

from __future__ import annotations

import sympy as sp

from app.cases.catalogue import solve_case
from app.cases.model import Case
from app.logging_setup import Logger


def forces_agree(case: Case, *, log: Logger) -> bool:
    """True when V and M of the two theories differ by exactly 0."""
    log.info("Comparing V and M...", case=case.name)
    euler = solve_case(case, "euler-bernoulli", log=log)
    timoshenko = solve_case(case, "timoshenko", log=log)
    # Each difference may contain Macaulay brackets; simplify to compare with 0
    agree = all(
        sp.simplify(euler.fields[name] - timoshenko.fields[name]) == 0
        for name in ("V", "M")
    )
    log.info("Comparing V and M succeeded.", case=case.name, agree=agree)
    return agree
