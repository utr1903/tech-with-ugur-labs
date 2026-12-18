"""Checks for the plain-text derivation."""

from __future__ import annotations

from app.cases.catalogue import case_named, solve_case
from app.logging_setup import Logger
from app.render.text import render_text


def test_text_has_titles_in_order_and_the_constant(log: Logger) -> None:
    # Property: every step title appears once, in order, and C₁ is printed.
    case = case_named("beam-cantilever-tip-force")
    solution = solve_case(case, "euler-bernoulli", log=log)
    text = "\n".join(render_text(case, solution))
    positions = [text.index(step.title) for step in solution.steps]
    assert positions == sorted(positions)
    assert any("C₁" in line for line in text.splitlines())
    assert "Reactions" in text
