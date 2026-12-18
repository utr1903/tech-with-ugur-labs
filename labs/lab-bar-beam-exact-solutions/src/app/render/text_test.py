"""Checks for the plain-text derivation."""

from __future__ import annotations

import sympy as sp

from app.cases.catalogue import case_named, solve_case
from app.cases.model import Case
from app.logging_setup import Logger
from app.render.text import render_text
from app.solve.model import Solution
from app.symbols import EI, KGA, L, P, X


def test_text_has_titles_in_order_and_the_constant(log: Logger) -> None:
    # Property: every step title appears once, in order, and C₁ is printed.
    case = case_named("beam-cantilever-tip-force")
    solution = solve_case(case, "euler-bernoulli", log=log)
    text = "\n".join(render_text(case, solution))
    positions = [text.index(step.title) for step in solution.steps]
    assert positions == sorted(positions)
    assert any("C₁" in line for line in text.splitlines())
    assert "Reactions" in text


def test_final_field_appears_tidied(log: Logger) -> None:
    # Property: w(x) = P x^2 (3L - x) / 6EI is printed as sp.pretty draws it.
    case = case_named("beam-cantilever-tip-force")
    text = "\n".join(render_text(case, solve_case(case, "euler-bernoulli", log=log)))
    rows = sp.pretty(P * X**2 * (3 * L - X) / (6 * EI), use_unicode=True).splitlines()
    assert all(row in text for row in rows)


def test_timoshenko_deflection_is_bending_plus_shear(log: Logger) -> None:
    # Property: the shear term P x / kGA follows the bending term on one equation.
    case = case_named("beam-cantilever-tip-force")
    text = "\n".join(render_text(case, solve_case(case, "timoshenko", log=log)))
    assert any("─ + ─" in row for row in text.splitlines())
    rows = sp.pretty(P * X / KGA, use_unicode=True).splitlines()
    assert all(row in text for row in rows)


def test_both_end_reactions_share_one_style(log: Logger) -> None:
    # Property: reactions at x = 0 and x = L are both written R(0) and R(L).
    case = case_named("beam-fixed-fixed-uniform")
    text = "\n".join(render_text(case, solve_case(case, "euler-bernoulli", log=log)))
    for name in ("R(0)", "R(L)", "M(0)", "M(L)"):
        assert name in text


def test_propped_timoshenko_defines_omega_once(log: Logger) -> None:
    # Property: the Omega line appears exactly once, before the fields.
    case: Case = case_named("beam-propped-uniform")
    solution: Solution = solve_case(case, "timoshenko", log=log)
    text = "\n".join(render_text(case, solution))
    assert text.count("Ω = EI/(κGA L²)") == 1
    assert "κGA" not in text.split("Put the constants into the fields")[1].replace(
        "Ω = EI/(κGA L²)", ""
    )


def test_bracket_reads_x_minus_a_with_its_power(log: Logger) -> None:
    # Property: a Macaulay bracket prints as <x - L/2>^n, every n kept as LaTeX does.
    case = case_named("beam-simple-midspan-force")
    text = "\n".join(render_text(case, solve_case(case, "euler-bernoulli", log=log)))
    assert "<- " not in text
    rows = text.splitlines()
    # V(x) = P/2 - P<x - L/2>^0 and M(x) = Px/2 - P<x - L/2>^1, after the solve.
    for start, power in (("  V(x) = ", "0"), ("  M(x) = ", "1")):
        at = max(i for i, row in enumerate(rows) if row.startswith(start))
        assert "<x - ─>" in rows[at]
        assert rows[at - 2].rstrip().endswith(power)
