"""The reference section of the lecture: the numbers every case uses.

Part 1's steel rectangle and loads, in SI units.
"""

from __future__ import annotations

YOUNGS_MODULUS = 210e9  # E in Pa
WIDTH = 0.05  # b in m
HEIGHT = 0.1  # h in m
LENGTH = 1.0  # L in m
AREA = WIDTH * HEIGHT  # A in m^2
AXIAL_STIFFNESS = YOUNGS_MODULUS * AREA  # EA in N
POINT_LOAD = 10e3  # P in N
LINE_LOAD = 10e3  # q_0 in N/m
DENSITY = 7850.0  # rho in kg/m^3
GRAVITY = 9.81  # g in m/s^2
OWN_WEIGHT = DENSITY * GRAVITY * AREA  # q = rho g A in N/m
TAPER = 0.5  # alpha of EA(x) = EA_0 (1 - alpha x / L)
