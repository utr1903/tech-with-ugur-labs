"""The four bar cases of the lecture, as data the numeric side evaluates.

Each case gives EA(x) and q(x) as polynomials, the end force, the
supports, and the parameters of part 1's exact solution.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from app import reference as ref
from app.errors import CaseError
from app.numeric.poly import Poly


@dataclass(frozen=True)
class BarCase:
    """One load case of a straight bar, fixed at x = 0."""

    name: str
    title: str
    length: float
    stiffness: Poly  # EA(x)
    load: Poly  # q(x)
    end_force: float  # P at x = L, 0 if none
    fixed_right: bool
    key_parameters: Mapping[str, float]  # names as in the answer key


_EA = Poly((ref.AXIAL_STIFFNESS,))
_NO_LOAD = Poly((0.0,))

CASES: Mapping[str, BarCase] = {
    case.name: case
    for case in (
        BarCase(
            name="bar-tip-force",
            title="Bar, tip force",
            length=ref.LENGTH,
            stiffness=_EA,
            load=_NO_LOAD,
            end_force=ref.POINT_LOAD,
            fixed_right=False,
            key_parameters={"EA": ref.AXIAL_STIFFNESS, "P": ref.POINT_LOAD},
        ),
        BarCase(
            name="bar-own-weight",
            title="Bar, own weight",
            length=ref.LENGTH,
            stiffness=_EA,
            load=Poly((ref.OWN_WEIGHT,)),
            end_force=0.0,
            fixed_right=False,
            key_parameters={
                "EA": ref.AXIAL_STIFFNESS,
                "L": ref.LENGTH,
                "q": ref.OWN_WEIGHT,
            },
        ),
        BarCase(
            name="bar-fixed-fixed-ramp",
            title="Bar fixed at both ends, ramp load",
            length=ref.LENGTH,
            stiffness=_EA,
            load=Poly((0.0, ref.LINE_LOAD / ref.LENGTH)),
            end_force=0.0,
            fixed_right=True,
            key_parameters={
                "EA": ref.AXIAL_STIFFNESS,
                "L": ref.LENGTH,
                "q0": ref.LINE_LOAD,
            },
        ),
        BarCase(
            name="bar-taper-tip-force",
            title="Tapered bar, tip force",
            length=ref.LENGTH,
            stiffness=Poly(
                (
                    ref.AXIAL_STIFFNESS,
                    -ref.AXIAL_STIFFNESS * ref.TAPER / ref.LENGTH,
                )
            ),
            load=_NO_LOAD,
            end_force=ref.POINT_LOAD,
            fixed_right=False,
            key_parameters={
                "alpha": ref.TAPER,
                "EA0": ref.AXIAL_STIFFNESS,
                "L": ref.LENGTH,
                "P": ref.POINT_LOAD,
            },
        ),
    )
}

CASE_NAMES = tuple(CASES)


def case_named(name: str) -> BarCase:
    """The case called `name`; a CaseError lists the valid names."""
    if name not in CASES:
        raise CaseError(f"unknown case {name!r}; valid cases: {', '.join(CASE_NAMES)}")
    return CASES[name]
