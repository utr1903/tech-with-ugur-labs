"""The lecture's reference section: the numbers the numerical checks of
step 6 and the figures use.

A steel rectangle (E = 210 GPa, nu = 0.3, b = 0.05 m, h = 0.1 m) and the
loads of the ten cases, in SI units. The symbolic solutions stay
symbolic; `numbers` gives every symbol one value so a solution can be
compared with a number-crunching solver.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import sympy as sp

from app.cases.bars import OWN_WEIGHT_CASE
from app.cases.model import Case
from app.symbols import ALPHA, EA, EA0, EI, KGA, Q0, L, P, Q

# The loads of the cases: P in N, q and q_0 in N/m
POINT_LOAD = 10e3
LINE_LOAD = 10e3
PEAK_LOAD = 10e3
# Own weight of the hanging bar, q = rho g A: density in kg/m^3, g in m/s^2
DENSITY = 7850.0
GRAVITY = 9.81
# The taper ratio alpha of A(x) = A_0 (1 - alpha x / L)
TAPER = 0.5


@dataclass(frozen=True)
class Section:
    """A rectangular cross-section of one material and one member length."""

    youngs_modulus: float  # E in Pa
    poisson: float  # nu
    width: float  # b in m
    height: float  # h in m
    shear_factor: float  # kappa
    length: float  # L in m

    @property
    def area(self) -> float:
        """A = b h."""
        return self.width * self.height

    @property
    def second_moment(self) -> float:
        """I = b h^3 / 12."""
        return self.width * self.height**3 / 12

    @property
    def shear_modulus(self) -> float:
        """G = E / (2 (1 + nu))."""
        return self.youngs_modulus / (2 * (1 + self.poisson))

    @property
    def axial_stiffness(self) -> float:
        """EA."""
        return self.youngs_modulus * self.area

    @property
    def bending_stiffness(self) -> float:
        """EI."""
        return self.youngs_modulus * self.second_moment

    @property
    def shear_stiffness(self) -> float:
        """kappa G A."""
        return self.shear_factor * self.shear_modulus * self.area

    @property
    def slenderness(self) -> float:
        """L / h."""
        return self.length / self.height


REFERENCE = Section(210e9, 0.3, 0.05, 0.1, 5 / 6, 1.0)
SHORT = replace(REFERENCE, length=0.2)


def numbers(case: Case, section: Section = REFERENCE) -> dict[sp.Symbol, float]:
    """The SI value of every symbol the case's solution can contain."""
    # The hanging bar's load is its own weight, rho g A per metre
    own_weight = DENSITY * GRAVITY * section.area
    line_load = own_weight if case.name == OWN_WEIGHT_CASE else LINE_LOAD
    return {
        L: section.length,
        P: POINT_LOAD,
        Q: line_load,
        Q0: PEAK_LOAD,
        ALPHA: TAPER,
        EA: section.axial_stiffness,
        EA0: section.axial_stiffness,  # EA at x = 0, where A = A_0
        EI: section.bending_stiffness,
        KGA: section.shear_stiffness,
    }
