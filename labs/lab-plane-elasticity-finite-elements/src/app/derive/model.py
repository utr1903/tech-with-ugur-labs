"""Every derivation is recorded: titled steps of equations, then a result.

Steps are data, so the text and LaTeX printers show the same derivation
and the tests read the result without parsing any output.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import sympy as sp


@dataclass(frozen=True)
class Step:
    """One line of the hand derivation: a title, equations, one sentence."""

    title: str
    equations: tuple[sp.Basic, ...]  # Eq, Matrix or Expr
    note: str = ""


@dataclass(frozen=True)
class Derivation:
    """A finished derivation: its steps and the result the tests read."""

    topic: str
    title: str
    steps: tuple[Step, ...]
    result: Mapping[str, Any]
