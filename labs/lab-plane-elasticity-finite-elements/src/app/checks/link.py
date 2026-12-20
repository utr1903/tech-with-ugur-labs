"""Lecture: the link to part 1, checked: the plane field against the beam keys.

On part 1's beam (L = 1 m) the plane key's tip deflection at the
centroid is w(L, 0) = P L^3 / (3 E I) + c L (59). With c = 0 it equals
part 1's Euler-Bernoulli key; with c = P h^2 / (8 I G) the shear term is
3/2 in units of P L / (G A), against part 1's Timoshenko 1/kappa = 1.2.
"""

from __future__ import annotations

from answer_key import beam_cantilever_tip_force_euler_bernoulli as euler_bernoulli
from answer_key import beam_cantilever_tip_force_timoshenko as timoshenko
from app import reference as ref
from app.checks.model import ROUNDING_LIMIT, CheckResult, record
from plane_key import cantilever_end_shear as plane

LENGTH = 1.0  # part 1's beam, in m
KAPPA = 5 / 6  # part 1's shear coefficient of a rectangle
CASE = "part 1 beam"
LIMIT = f"{ROUNDING_LIMIT:.0e}"

E, NU, P, H = ref.YOUNGS_MODULUS, ref.POISSON, ref.END_SHEAR, ref.HEIGHT
INERTIA = ref.SECOND_MOMENT
G = E / (2 * (1 + NU))
AREA = ref.WIDTH * ref.HEIGHT
ROOTS = (0.0, P * H**2 / (8 * INERTIA * G))


def _tip(root: float) -> float:
    """The plane key's w(L, 0) with the root constant c = `root`."""
    return plane.w(LENGTH, 0.0, E=E, nu=NU, I=INERTIA, P=P, L=LENGTH, h=H, root=root)


def _coefficient(root: float) -> float:
    """(w(L, 0) - P L^3 / (3 E I)) in units of P L / (G A)."""
    return (_tip(root) - P * LENGTH**3 / (3 * E * INERTIA)) / (
        P * LENGTH / (G * AREA)
    )  # (59)


def _line(computed: str, value: float, *, limit: str, passed: bool) -> CheckResult:
    """One link record."""
    return record(
        "link",
        CASE,
        "",
        "L = 1 m",
        computed,
        value,
        limit=limit,
        passed=passed,
        shown=f"{value:.12g}" if abs(value) > ROUNDING_LIMIT else None,
    )


def check_link(*, roots: tuple[float, float] = ROOTS) -> tuple[CheckResult, ...]:
    """Check 8: four lines; `roots` are the two root constants c."""
    eb = euler_bernoulli.w(LENGTH, EI=E * INERTIA, L=LENGTH, P=P)
    match = abs(_tip(roots[0]) - eb) / eb
    first, second = _coefficient(roots[0]), _coefficient(roots[1])
    timo = timoshenko.w(LENGTH, EI=E * INERTIA, kGA=KAPPA * G * AREA, L=LENGTH, P=P)
    part1 = (timo - eb) / (P * LENGTH / (G * AREA))
    return (
        _line(
            "|w(L, 0) - part 1 Euler-Bernoulli w(L)| / w(L), c = 0",
            match,
            limit=LIMIT,
            passed=match <= ROUNDING_LIMIT,
        ),
        _line(
            "shear term of w(L, 0) / (P L / (G A)), c = 0",
            first,
            limit=f"0, ±{LIMIT}",
            passed=abs(first) <= ROUNDING_LIMIT,
        ),
        _line(
            "shear term of w(L, 0) / (P L / (G A)), c = P h^2 / (8 I G)",
            second,
            limit=f"1.5, ±{LIMIT} relative",
            passed=abs(second - 1.5) <= ROUNDING_LIMIT * 1.5,
        ),
        _line(
            "part 1 Timoshenko: (w(L) - Euler-Bernoulli w(L)) / (P L / (G A))",
            part1,
            limit=f"1/kappa = 1.2 (kappa = 5/6), ±{LIMIT} relative",
            passed=abs(part1 - 1 / KAPPA) <= ROUNDING_LIMIT / KAPPA,
        ),
    )
