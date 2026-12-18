"""Checks for the handbook display form of results."""

from __future__ import annotations

import sympy as sp

from app.cases.model import Case
from app.cases.reactions import reactions
from app.render.display import handbook_line, shown_terms, uses_omega, value_of
from app.render.shown import FIELDS_TITLE
from app.solve.model import Solution
from app.symbols import EI, KGA, OMEGA, L, P, Q, X

Solved = tuple[tuple[Case, Solution], ...]


def test_timoshenko_split_is_bending_then_shear() -> None:
    # Property: a/EI + b/kGA is shown as two terms, bending first.
    expr = P * X / KGA + L * P * X**2 / (2 * EI) - P * X**3 / (6 * EI)
    bending, shear = shown_terms(expr)
    assert str(bending) == "P*x**2*(3*L - x)/(6*EI)"
    assert str(shear) == "P*x/κGA"


def test_unsplittable_result_uses_omega() -> None:
    # Property: 3qL(4EI + L^2 kGA) / (24 EI + 8 L^2 kGA) reads 3Lq(4Ω+1)/(8(3Ω+1)).
    expr = 3 * L * Q * (4 * EI + L**2 * KGA) / (24 * EI + 8 * L**2 * KGA)
    (term,) = shown_terms(expr)
    assert term.has(OMEGA)
    assert not term.has(KGA)
    assert sp.pretty(term, use_unicode=False).count("(3*Omega + 1)") == 1


def test_brackets_are_expanded_to_single_level_terms() -> None:
    # Property: nested fractions around a bracket become a flat sum of terms.
    bracket = sp.SingularityFunction(X, L / 2, 3)
    expr = L**2 * P * X / (16 * EI) - (P * X**3 / 12 - P * bracket / 6) / EI
    terms = shown_terms(expr)
    assert len(terms) == 3
    assert terms[-1].has(sp.SingularityFunction)
    assert sp.simplify(sp.Add(*terms) - expr) == 0


def test_field_without_kga_is_unchanged_in_value() -> None:
    # Property: a field with no kGA keeps its value and has one term.
    expr = P * (X - L)
    (term,) = shown_terms(expr)
    assert sp.simplify(term - expr) == 0


def test_shown_form_equals_the_solver_for_all_sixteen(solved: Solved) -> None:
    # Property: displayed fields and reactions equal the solver's (Omega put back).
    omega = EI / (KGA * L**2)
    for case, solution in solved:
        last = solution.steps[-1]
        assert last.title == FIELDS_TITLE
        for equation in last.equations:
            shown = value_of(handbook_line(equation)).subs(OMEGA, omega)
            assert sp.simplify(shown - equation.rhs) == 0
        for reaction in reactions(case, solution):
            line = handbook_line(sp.Eq(sp.Symbol(reaction.name), reaction.value))
            assert sp.simplify(value_of(line).subs(OMEGA, omega) - reaction.value) == 0


def test_only_the_propped_timoshenko_beam_uses_omega(solved: Solved) -> None:
    # Property: Omega appears in exactly one of the sixteen solutions.
    users = [
        (c.name, s.theory)
        for c, s in solved
        if uses_omega(tuple(handbook_line(e) for e in s.steps[-1].equations))
    ]
    assert users == [("beam-propped-uniform", "timoshenko")]
