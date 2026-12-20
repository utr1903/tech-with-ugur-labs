"""Tests tying the derivations to the numeric loops, and the printers."""

from __future__ import annotations

import math
import re

import pytest
import sympy as sp

from app.derive.gauss import derive_gauss
from app.derive.mapping import derive_mapping
from app.derive.model import Derivation
from app.derive.shape import derive_shape
from app.derive.symbols import ELL, X1, XI
from app.derive.topics import TOPICS
from app.derive.unit_force import derive_unit_force_response
from app.numeric.quadrature import RULES
from app.numeric.shape import shape_slopes, shape_values
from app.render.latex import render_latex
from app.render.text import render_text

SAMPLES = (-1.0, -0.6, 0.0, 0.35, 1.0)


@pytest.mark.parametrize("order", [1, 2])
def test_numeric_shape_equals_derived(order: int) -> None:
    # Property: the loops' psi_a and slopes equal the derived ones at 5 xi, 1e-14.
    psi = derive_shape(order).result["psi"]
    for xi in SAMPLES:
        for a, f in enumerate(psi):
            assert float(f.subs(XI, xi)) == pytest.approx(
                shape_values(order, xi)[a], abs=1e-14
            )
            assert float(sp.diff(f, XI).subs(XI, xi)) == pytest.approx(
                shape_slopes(order, xi)[a], abs=1e-14
            )


@pytest.mark.parametrize("order", [1, 2])
def test_shape_is_one_at_own_node_and_sums_to_one(order: int) -> None:
    # Property: psi_a(xi_b) = delta_ab exactly and the functions sum to 1.
    result = derive_shape(order).result
    for a, f in enumerate(result["psi"]):
        for b, node in enumerate(result["nodes"]):
            assert f.subs(XI, node) == int(a == b)
    assert sp.simplify(sum(result["psi"])) == 1


@pytest.mark.parametrize("n", [1, 2, 3])
def test_numeric_rule_equals_derived(n: int) -> None:
    # Property: derived Gauss points and weights equal the numeric rule, 1e-15.
    result = derive_gauss(n).result
    for derived, numeric in zip(result["points"], RULES[n].points, strict=True):
        assert float(derived) == pytest.approx(numeric, abs=1e-15)
    for derived, numeric in zip(result["weights"], RULES[n].weights, strict=True):
        assert float(derived) == pytest.approx(numeric, abs=1e-15)


@pytest.mark.parametrize("n", [1, 2, 3])
def test_rule_exact_to_2n_minus_1_and_misses_2n(n: int) -> None:
    # Property: RULES[n] is exact for xi^m, m <= 2n-1, and off by >1e-3 at 2n.
    rule = RULES[n]
    for m in range(2 * n + 1):
        exact = 0.0 if m % 2 else 2 / (m + 1)
        got = math.fsum(
            w * p**m for p, w in zip(rule.points, rule.weights, strict=True)
        )
        if m < 2 * n:
            assert abs(got - exact) < 1e-14
        else:
            assert abs(got - exact) > 1e-3
    assert derive_gauss(n).result["first_missed_degree"] == 2 * n


def test_mapping_jacobian() -> None:
    # Property: x(xi) hits both end nodes and dx/dxi = l_e/2.
    result = derive_mapping().result
    assert result["jacobian"] == ELL / 2
    assert result["x"].subs(XI, -1) == X1
    assert sp.simplify(result["x"].subs(XI, 1) - X1 - ELL) == 0
    assert result["slopes"] == (-1 / ELL, 1 / ELL)


@pytest.mark.parametrize(
    "derivation",
    [
        derive_shape(1),
        derive_shape(2),
        derive_mapping(),
        derive_gauss(2),
        derive_gauss(3),
    ],
)
def test_latex_has_no_unbalanced_braces_and_text_has_no_latex(
    derivation: Derivation,
) -> None:
    # Property: LaTeX braces balance and no `$` or backslash is in the text.
    latex = render_latex(derivation)
    assert latex.count("{") == latex.count("}")
    assert latex.count("$$") % 2 == 0
    blocks = re.findall(r"\$\$(.*?)\$\$", latex)
    assert blocks
    assert not re.search(r"[ψξωℓ₀-₉]", "".join(blocks))
    text = render_text(derivation)
    assert "$" not in text and "\\" not in text
    assert "ψ" in text or "ξ" in text


@pytest.mark.parametrize("n", [1, 2, 3])
def test_first_missed_degree_is_computed_from_the_derived_rule(n: int) -> None:
    # Property: the derived rule first fails at degree 2n, with a different value.
    result = derive_gauss(n).result
    assert result["first_missed_degree"] == 2 * n
    assert result["missed_value"] != result["exact_value"]
    assert result["exact_value"] == sp.Rational(2, 2 * n + 1)


def test_latex_golden_line_for_the_quadratic_middle_function() -> None:
    # Property: psi_2 of the quadratic element prints as one exact LaTeX line.
    assert r"$$ \psi_{2}{\left(\xi \right)} = 1 - \xi^{2} $$" in render_latex(
        derive_shape(2)
    )


@pytest.mark.parametrize("topic", list(TOPICS))
def test_latex_blocks_are_ascii_for_every_topic(topic: str) -> None:
    # Property: every `$$` block of every topic is plain ASCII, so GitHub renders it.
    blocks = re.findall(r"\$\$(.*?)\$\$", render_latex(TOPICS[topic]()))
    assert blocks
    assert all(block.isascii() for block in blocks)


def test_unit_force_names_print_as_commands_and_coefficients_as_plain_text() -> None:
    # Property: a(Γ_i, v) prints as \Gamma_i in LaTeX; c_10 is c_{1,0} only in LaTeX.
    latex = render_latex(derive_unit_force_response())
    assert r"a(\Gamma_i, v)" in latex
    shape = derive_shape(1)
    assert "c_{" not in render_text(shape)
    assert "c_{1,0}" in render_latex(shape)
