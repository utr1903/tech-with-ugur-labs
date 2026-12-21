"""The reference section of the lecture: the numbers every case uses.

Part 1's steel rectangle, now loaded in its own plane, in SI units.
"""

from __future__ import annotations

YOUNGS_MODULUS = 210e9  # E in Pa
POISSON = 0.3  # nu
WIDTH = 0.05  # b in m
HEIGHT = 0.1  # h in m
END_MOMENT = 10e3  # M in N m
END_SHEAR = 10e3  # P in N
MOMENT_LENGTH = 1.0  # L of the end-moment cantilever in m
SHEAR_LENGTH = 0.1  # L of the end-shear cantilever in m
SECOND_MOMENT = WIDTH * HEIGHT**3 / 12  # I in m^4
