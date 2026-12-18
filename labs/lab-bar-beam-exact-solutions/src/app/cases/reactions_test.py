"""Checks for support reactions and the applied load totals."""

from __future__ import annotations

import sympy as sp

from app.cases.catalogue import CASES, case_named
from app.cases.model import Case
from app.cases.reactions import applied_force, applied_moment, reactions
from app.solve.model import Solution
from app.symbols import Q0, L, P, Q

Solved = tuple[tuple[Case, Solution], ...]


def _reactions(solved: Solved, name: str, theory: str) -> dict[str, sp.Expr]:
    """Reactions of one solution, by name."""
    for case, solution in solved:
        if case.name == name and solution.theory == theory:
            return {r.name: r.value for r in reactions(case, solution)}
    raise AssertionError(name)


def test_fixed_fixed_ramp(solved: Solved) -> None:
    # Property: R_0 = q0 L / 6 and R_L = q0 L / 3.
    r = _reactions(solved, "bar-fixed-fixed-ramp", "bar")
    assert set(r) == {"R_0", "R_L"}
    assert sp.simplify(r["R_0"] - Q0 * L / 6) == 0
    assert sp.simplify(r["R_L"] - Q0 * L / 3) == 0


def test_propped_euler_bernoulli(solved: Solved) -> None:
    # Property: R_L = 3 q L / 8 and M_0 = -q L^2 / 8, with no M_L.
    r = _reactions(solved, "beam-propped-uniform", "euler-bernoulli")
    assert sp.simplify(r["R_L"] - 3 * Q * L / 8) == 0
    assert sp.simplify(r["M_0"] + Q * L**2 / 8) == 0
    assert "M_L" not in r


def test_free_end_has_no_reaction(solved: Solved) -> None:
    # Property: a cantilever reports R_0 and M_0 only.
    r = _reactions(solved, "beam-cantilever-tip-force", "timoshenko")
    assert set(r) == {"R_0", "M_0"}
    assert sp.simplify(r["R_0"] - P) == 0


def test_pinned_ends_have_forces_only(solved: Solved) -> None:
    # Property: pinned and roller ends carry R_0 and R_L but no moment.
    r = _reactions(solved, "beam-simple-uniform", "euler-bernoulli")
    assert set(r) == {"R_0", "R_L"}


def test_applied_totals() -> None:
    # Property: the midspan force integrates to P and q to q L.
    assert applied_force(case_named("beam-simple-midspan-force")) == P
    assert applied_moment(case_named("beam-simple-midspan-force")) == P * L / 2
    assert applied_force(case_named("beam-simple-uniform")) == Q * L
    assert len(CASES) == 10
