"""Lecture: the answer key from part 1: the exact solution of a case.

Every check compares the numeric results with these two functions.
"""

from __future__ import annotations

from collections.abc import Callable

from answer_key import SOLUTIONS
from app.cases import BarCase


def _field(case: BarCase, field: str) -> Callable[[float], float]:
    """The key's `field` of `case` as a function of x alone."""
    function = SOLUTIONS[(case.name, "bar")].fields[field]
    parameters = case.key_parameters

    def evaluate_field(x: float) -> float:
        return float(function(x, **parameters))

    return evaluate_field


def exact_u(case: BarCase) -> Callable[[float], float]:
    """The exact displacement u(x) of the case."""
    return _field(case, "u")


def exact_n(case: BarCase) -> Callable[[float], float]:
    """The exact normal force N(x) of the case."""
    return _field(case, "N")
