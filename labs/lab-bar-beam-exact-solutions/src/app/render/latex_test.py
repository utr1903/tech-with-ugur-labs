"""Checks for the LaTeX derivation."""

from __future__ import annotations

from app.cases.catalogue import case_named, solve_case
from app.cases.model import Case
from app.logging_setup import Logger
from app.render.latex import render_latex
from app.solve.model import Solution


def test_latex_blocks_are_balanced_and_name_the_shear_stiffness(log: Logger) -> None:
    # Property: $$ delimiters pair up and kappa GA is spelled out.
    case = case_named("beam-cantilever-tip-force")
    solution = solve_case(case, "timoshenko", log=log)
    text = "\n".join(render_latex(case, solution))
    assert text.count("$$") % 2 == 0
    assert text.count("$$") > 0
    assert r"\kappa GA" in text


Solved = tuple[tuple[Case, Solution], ...]


def test_no_derivation_prints_kga_with_a_bare_power(solved: Solved) -> None:
    # Property: in all sixteen derivations `GA^{` never occurs.
    for case, solution in solved:
        assert "GA^{" not in "\n".join(render_latex(case, solution))


def test_rotation_is_varphi(log: Logger) -> None:
    # Property: the rotation prints as \varphi and never as \phi.
    case = case_named("beam-cantilever-tip-force")
    text = "\n".join(render_latex(case, solve_case(case, "euler-bernoulli", log=log)))
    assert r"\varphi{\left(x \right)}" in text
    assert r"\phi" not in text.replace(r"\varphi", "")


def test_final_field_appears_tidied(log: Logger) -> None:
    # Property: the Timoshenko deflection is bending term plus shear term.
    case = case_named("beam-cantilever-tip-force")
    text = "\n".join(render_latex(case, solve_case(case, "timoshenko", log=log)))
    expected = r"\frac{P x^{2} \left(3 L - x\right)}{6 EI} + \frac{P x}{\kappa GA}"
    assert expected in text


def test_bracket_reads_x_minus_a(log: Logger) -> None:
    # Property: a Macaulay bracket prints as <x - L/2>, not <-L/2 + x>.
    case = case_named("beam-simple-midspan-force")
    text = "\n".join(render_latex(case, solve_case(case, "euler-bernoulli", log=log)))
    assert r"\left\langle x - \frac{L}{2}\right\rangle^{3}" in text
    assert "- \\frac{L}{2} + x" not in text


def test_propped_timoshenko_defines_omega(log: Logger) -> None:
    # Property: the Omega definition precedes fields written in Omega.
    case = case_named("beam-propped-uniform")
    text = "\n".join(render_latex(case, solve_case(case, "timoshenko", log=log)))
    assert r"\Omega = \frac{EI}{L^{2} \kappa GA}" in text
    fields = text.index("Put the constants into the fields")
    assert fields < text.index(r"\Omega =") < text.index("w{", fields)
