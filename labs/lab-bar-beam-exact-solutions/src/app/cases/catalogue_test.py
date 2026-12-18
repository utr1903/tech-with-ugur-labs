"""Checks for the catalogue of the ten load cases."""

from __future__ import annotations

import pytest
import sympy as sp

from app.cases.catalogue import (
    BEAM_THEORIES,
    CASES,
    case_named,
    solve_case,
    theories_of,
)
from app.cases.model import Case
from app.errors import CaseError
from app.logging_setup import Logger
from app.solve.model import Solution
from app.symbols import ALPHA, EA, EA0, EI, KGA, L, P, Q, X

NAMES = (
    "bar-tip-force",
    "bar-own-weight",
    "bar-fixed-fixed-ramp",
    "bar-taper-tip-force",
    "beam-cantilever-tip-force",
    "beam-cantilever-uniform",
    "beam-simple-uniform",
    "beam-simple-midspan-force",
    "beam-fixed-fixed-uniform",
    "beam-propped-uniform",
)

# name -> (bending part, shear part) of the headline deflection
BEAM_KEY = {
    "beam-cantilever-tip-force": (P * L**3 / (3 * EI), P * L / KGA),
    "beam-cantilever-uniform": (Q * L**4 / (8 * EI), Q * L**2 / (2 * KGA)),
    "beam-simple-uniform": (5 * Q * L**4 / (384 * EI), Q * L**2 / (8 * KGA)),
    "beam-simple-midspan-force": (P * L**3 / (48 * EI), P * L / (4 * KGA)),
    "beam-fixed-fixed-uniform": (Q * L**4 / (384 * EI), Q * L**2 / (8 * KGA)),
}


def _headline(case: Case, solution: Solution) -> sp.Expr:
    """The case's headline field at the headline point."""
    return solution.fields[case.headline_field].subs(X, case.headline_at)


def test_names_are_the_ten_in_order() -> None:
    # Property: the catalogue lists the ten cases in the lecture's order.
    assert tuple(c.name for c in CASES) == NAMES


def test_sixteen_solutions(solved: tuple[tuple[Case, Solution], ...]) -> None:
    # Property: 4 bars + 6 beams x 2 theories = 16 solutions, in catalogue order.
    assert len(solved) == 16
    assert [c.name for c, _ in solved] == [
        c.name for c in CASES for _ in theories_of(c)
    ]


def test_bar_key_results(solved: tuple[tuple[Case, Solution], ...]) -> None:
    # Property: the three bar displacement formulas hold as functions of x.
    by_name = {c.name: s for c, s in solved if c.structure == "bar"}
    expected = {
        "bar-tip-force": P * X / EA,
        "bar-own-weight": Q * (L * X - X**2 / 2) / EA,
        "bar-taper-tip-force": -P * L / (EA0 * ALPHA) * sp.log(1 - ALPHA * X / L),
    }
    for name, formula in expected.items():
        assert sp.simplify(by_name[name].fields["u"] - formula) == 0


@pytest.mark.parametrize("name", sorted(BEAM_KEY))
def test_beam_key_results(name: str, solved: tuple[tuple[Case, Solution], ...]) -> None:
    # Property: w at the headline point is the bending part, plus the shear
    # part for Timoshenko.
    bending, shear = BEAM_KEY[name]
    for case, solution in solved:
        if case.name != name:
            continue
        extra = shear if solution.theory == "timoshenko" else 0
        assert sp.simplify(_headline(case, solution) - bending - extra) == 0


def test_propped_beam_headline_is_the_reaction_shear(
    solved: tuple[tuple[Case, Solution], ...],
) -> None:
    # Property: V(L) = -R_L with R_L = 3qL/8 (1+4 Omega)/(1+3 Omega).
    omega = EI / (KGA * L**2)
    for case, solution in solved:
        if case.name != "beam-propped-uniform":
            continue
        factor = (1 + 4 * omega) / (1 + 3 * omega)
        eb = solution.theory == "euler-bernoulli"
        reaction = 3 * Q * L / 8 * (1 if eb else factor)
        assert case.headline_field == "V"
        assert sp.simplify(_headline(case, solution) + reaction) == 0


def test_theories() -> None:
    # Property: bars have one theory, beams the two beam theories.
    assert theories_of(case_named("bar-tip-force")) == ("bar",)
    assert theories_of(case_named("beam-propped-uniform")) == BEAM_THEORIES


def test_unknown_case_lists_the_valid_names() -> None:
    # Property: the error names every valid case.
    with pytest.raises(CaseError) as raised:
        case_named("beam-nothing")
    assert all(n in str(raised.value) for n in NAMES)


def test_wrong_theory_is_refused(log: Logger) -> None:
    # Property: a bar solved with a beam theory raises CaseError naming "bar".
    with pytest.raises(CaseError, match="bar"):
        solve_case(case_named("bar-tip-force"), "timoshenko", log=log)
