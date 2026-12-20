"""Lecture: where part 1 stopped: the stiffness EA(x) and the load q(x) as polynomials.

A case gives both as a list of coefficients, so the element routines can
evaluate them at any Gauss point.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Poly:
    """A polynomial c0 + c1 x + c2 x^2 + ... given by its coefficients."""

    coefficients: tuple[float, ...]

    @property
    def degree(self) -> int:
        """The highest power with a non-zero coefficient; 0 for the zero polynomial."""
        for power in range(len(self.coefficients) - 1, 0, -1):
            if self.coefficients[power] != 0.0:
                return power
        return 0


def evaluate(poly: Poly, x: float) -> float:
    """Value of `poly` at `x` by Horner's rule."""
    value = 0.0
    for coefficient in reversed(poly.coefficients):
        value = value * x + coefficient
    return value
