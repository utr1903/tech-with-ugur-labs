"""Tests of the two printers on every derivation of the lecture so far."""

from __future__ import annotations

import re

import pytest

from app.derive.equilibrium import derive_equilibrium
from app.derive.kinematics import derive_rigid_body, derive_strain
from app.derive.model import Derivation
from app.derive.plane import derive_plane_strain, derive_plane_stress
from app.derive.tensors import derive_elasticity, derive_voigt_energy
from app.derive.weak_form import derive_weak_form
from app.render.latex import render_latex
from app.render.text import render_text

DERIVATIONS = (
    derive_strain,
    derive_rigid_body,
    derive_equilibrium,
    derive_elasticity,
    derive_plane_stress,
    derive_plane_strain,
    derive_voigt_energy,
    derive_weak_form,
)


def _blocks(latex: str) -> list[str]:
    """The contents of every `$$ ... $$` block."""
    return re.findall(r"\$\$(.*?)\$\$", latex)


@pytest.mark.parametrize("derive", DERIVATIONS, ids=lambda f: f.__name__)
def test_latex_ascii_and_balanced(derive: object) -> None:
    # Property: every $$ block is ASCII with balanced braces, and the text has
    # no `$` and no backslash.
    assert callable(derive)
    derivation = derive()
    assert isinstance(derivation, Derivation)
    latex = render_latex(derivation)
    blocks = _blocks(latex)
    assert blocks
    assert latex.count("$$") % 2 == 0
    for block in blocks:
        assert block.isascii(), block
        assert block.count("{") == block.count("}"), block
    text = render_text(derivation)
    assert "$" not in text
    assert "\\" not in text


def test_names_print_as_the_notation_table_says() -> None:
    # Property: lambda-bar, beta, the normal m and epsilon print as their commands.
    stress = render_latex(derive_plane_stress())
    assert r"\bar\lambda" in stress
    assert r"\varepsilon_{xx}" in stress
    weak = render_latex(derive_weak_form())
    assert r"\beta_{x}" in weak
    assert r"\bar{t}_{x}" in weak
    balance = render_latex(derive_equilibrium())
    assert "m_{x}" in balance
    assert not re.search(r"(?<![a-zA-Z\\])n_\{", balance + weak)


def test_every_step_has_a_title_equations_and_a_note() -> None:
    # Property: no step is empty: each has a title, an equation and a sentence.
    for derive in DERIVATIONS:
        for step in derive().steps:
            assert step.title
            assert step.equations
            assert step.note
