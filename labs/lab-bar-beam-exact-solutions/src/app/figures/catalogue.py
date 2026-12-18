"""Every figure of the README, once: its file name and how to draw it.

Used by the figures step of the lecture and by the render test, so both
read this one list and cannot drift apart.
"""

from __future__ import annotations

from collections.abc import Callable

from matplotlib.figure import Figure

from app.figures.kinematics import draw_beam_kinematics
from app.figures.slices import draw_bar_slice, draw_beam_slice

FIGURES: tuple[tuple[str, Callable[[], Figure]], ...] = (
    ("bar-slice.svg", draw_bar_slice),
    ("beam-slice.svg", draw_beam_slice),
    ("beam-kinematics.svg", draw_beam_kinematics),
)

FIGURE_FILES = tuple(name for name, _ in FIGURES)
