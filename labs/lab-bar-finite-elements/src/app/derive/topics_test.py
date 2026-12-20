"""Tests of the topic table and of the two sides staying apart."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from app.derive.topics import TOPICS, topic_named
from app.errors import TopicError
from app.render.latex import render_latex
from app.render.text import render_text

APP = Path(__file__).resolve().parents[1]
NAMES = (
    "weak-form",
    "potential-energy",
    "shape-linear",
    "shape-quadratic",
    "mapping",
    "stiffness-linear",
    "stiffness-quadratic",
    "stiffness-taper",
    "load-linear",
    "load-quadratic",
    "gauss-1",
    "gauss-2",
    "gauss-3",
    "unit-force-response",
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


def test_topics_are_the_fourteen_in_lecture_order() -> None:
    # Property: the table holds exactly the 14 topic names, in lecture order.
    assert tuple(TOPICS) == NAMES


def test_sides_do_not_import_each_other() -> None:
    # Property: no sympy/app.derive under app/numeric, no app.numeric under app/derive.
    for name, modules in _imports("numeric").items():
        for module in modules:
            assert not module.startswith(("sympy", "app.derive")), (name, module)
    for name, modules in _imports("derive").items():
        for module in modules:
            assert not module.startswith("app.numeric"), (name, module)


@pytest.mark.parametrize("name", NAMES)
def test_every_topic_renders_both_formats_non_empty(name: str) -> None:
    # Property: each topic prints as text and as LaTeX with at least one step.
    derivation = topic_named(name)()
    assert derivation.steps
    assert render_text(derivation).strip()
    latex = render_latex(derivation)
    assert "$$" in latex
    assert latex.count("{") == latex.count("}")


def test_unknown_topic_lists_the_valid_names() -> None:
    # Property: TopicError names every valid topic.
    with pytest.raises(TopicError) as raised:
        topic_named("gauss-4")
    assert all(name in str(raised.value) for name in NAMES)
