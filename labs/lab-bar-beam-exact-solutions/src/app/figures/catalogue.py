"""Every figure of the README, once: its file name and how to draw it.

Used by the figures step of the lecture and by the render test, so both
read this one list and cannot drift apart: the three derivation
figures, one figure per load case in the catalogue's order, and the
two comparisons of the beam theories.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from matplotlib.figure import Figure

from app.cases.catalogue import CASES
from app.figures.case_draw import draw_case
from app.figures.compare_draw import draw_ratio, draw_short_slender
from app.figures.kinematics import draw_beam_kinematics
from app.figures.slices import draw_bar_slice, draw_beam_slice

FIGURES: tuple[tuple[str, Callable[[], Figure]], ...] = (
    ("bar-slice.svg", draw_bar_slice),
    ("beam-slice.svg", draw_beam_slice),
    ("beam-kinematics.svg", draw_beam_kinematics),
    *((f"{case.name}.svg", partial(draw_case, case)) for case in CASES),
    ("theories-short-slender.svg", draw_short_slender),
    ("deflection-ratio.svg", draw_ratio),
)

FIGURE_FILES = tuple(name for name, _ in FIGURES)
