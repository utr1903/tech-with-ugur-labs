"""Checks for the LaTeX derivation."""

from __future__ import annotations

from app.cases.catalogue import case_named, solve_case
from app.logging_setup import Logger
from app.render.latex import render_latex


def test_latex_blocks_are_balanced_and_name_the_shear_stiffness(log: Logger) -> None:
    # Property: $$ delimiters pair up and kappa GA is spelled out.
    case = case_named("beam-cantilever-tip-force")
    solution = solve_case(case, "timoshenko", log=log)
    text = "\n".join(render_latex(case, solution))
    assert text.count("$$") % 2 == 0
    assert text.count("$$") > 0
    assert r"\kappa GA" in text
