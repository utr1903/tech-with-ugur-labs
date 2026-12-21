"""Tests of the topic table and of the two sides staying apart."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
import sympy as sp

from app.derive.topics import TOPICS, topic_named
from app.errors import TopicError
from app.render.latex import render_latex
from app.render.text import render_text

APP = Path(__file__).resolve().parents[1]
NAMES = (
    "strain",
    "rigid-body",
    "equilibrium",
    "elasticity",
    "plane-stress",
    "plane-strain",
    "voigt-energy",
    "weak-form",
    "shape-t3",
    "stiffness-t3",
    "shape-q4",
    "mapping-q4",
    "gauss-triangle-1",
    "gauss-triangle-3",
    "gauss-4",
    "gauss-square",
    "edge-load",
    "body-load",
    "exact-patch",
    "exact-end-moment",
    "exact-end-shear",
    "locking",
    "part-1-link",
)


def _imports(folder: str) -> dict[str, set[str]]:
    """The modules each non-test file under `folder` imports."""
    found: dict[str, set[str]] = {}
    for path in sorted((APP / folder).rglob("*.py")):
        if path.name.endswith("_test.py") or path.name == "conftest.py":
            continue
        names: set[str] = set()
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                # a relative import would hide the package it comes from
                assert node.level == 0, f"relative import in {path.name}"
                module = node.module or ""
                names.add(module)
                names.update(f"{module}.{alias.name}" for alias in node.names)
        found[str(path.relative_to(APP))] = names
    return found


def test_topics_are_the_lecture_in_order() -> None:
    # Property: the table holds exactly the 23 topic names, in lecture order,
    # and each derivation carries its own topic name.
    assert tuple(TOPICS) == NAMES
    for name in ("shape-t3", "gauss-4", "exact-end-shear", "part-1-link"):
        assert topic_named(name)().topic == name


def test_sides_do_not_import_each_other() -> None:
    # Property: no sympy, app.derive or plane_key under app/numeric; no
    # app.numeric or plane_key under app/derive.
    for name, modules in _imports("numeric").items():
        for module in modules:
            assert not module.startswith(("sympy", "app.derive")), (name, module)
    for name, modules in _imports("derive").items():
        for module in modules:
            assert not module.startswith(("app.numeric", "plane_key")), (name, module)


@pytest.mark.parametrize("name", NAMES)
def test_every_topic_renders_both_formats_non_empty(name: str) -> None:
    # Property: each topic prints as text and as ASCII LaTeX with balanced
    # braces, and every step has a title, equations and a note.
    derivation = topic_named(name)()
    assert derivation.steps
    assert render_text(derivation).strip()
    latex = render_latex(derivation)
    assert "$$" in latex
    assert latex.count("{") == latex.count("}")
    for block in latex.split("$$")[1::2]:
        assert block.isascii(), block
    for step in derivation.steps:
        assert step.title
        assert step.equations
        assert step.note


# The widest text line a topic may print: a wide terminal, not a scroll.
WIDEST = 160


@pytest.mark.parametrize("name", NAMES)
def test_every_text_line_fits_a_terminal(name: str) -> None:
    # Property: no line of a topic's text output is wider than 160 columns.
    lines = render_text(topic_named(name)()).splitlines()
    widest = max(lines, key=len)
    assert len(widest) <= WIDEST, (len(widest), widest[:80])


def test_unknown_topic_lists_the_valid_names() -> None:
    # Property: TopicError names every valid topic.
    with pytest.raises(TopicError) as raised:
        topic_named("gauss-9")
    assert all(name in str(raised.value) for name in NAMES)


# Names that would collide with the notation table: x_1 = x, u_1 = u, s
# (arc length) or t (the traction, its only allowed use: no bare t here
# except equilibrium's vector t), xi_k of a Gauss point (xi_1 is a
# reference coordinate), u_h for u^h.
COLLIDING = (
    {f"{letter}_{a}" for letter in "xzuw" for a in range(1, 5)}
    | {"s", "s_a", "t_a", "ξ_3", "ξ_4", "ξ_k", "ξ_m", "u_h", "w_h", "ε_h"}
    | {f"ω_{k}" for k in (*range(1, 5), "k", "m")}
)


def _names(item: object) -> set[str]:
    """The names of every symbol in a step equation, matrices included."""
    if isinstance(item, sp.MatrixBase):
        return set().union(*(_names(v) for v in item))
    if isinstance(item, sp.Basic):
        found = {str(s) for s in item.free_symbols}
        for matrix in item.atoms(sp.MatrixBase):
            found |= _names(matrix)
        return found
    return set()


@pytest.mark.parametrize("name", NAMES)
def test_no_step_prints_a_colliding_name(name: str) -> None:
    # Property: no equation of any topic uses x_1-style node names, u_1-style
    # nodal values, a bare s, or xi_k / omega_k for a line-rule point.
    for step in topic_named(name)().steps:
        for item in step.equations:
            clash = _names(item) & COLLIDING
            assert not clash, (step.title, clash)
