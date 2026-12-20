"""Every figure of the README, once: its file name and how to draw it.

Used by the figures step of the lecture and by the render test, so both
read this one list and cannot drift apart. Figures stand in the order of
the lecture; the list is filled in as the lecture's steps are written.
"""

from __future__ import annotations

from collections.abc import Callable

from matplotlib.figure import Figure

from app.figures.bmatrix_draw import draw_b_matrix
from app.figures.gauss_draw import draw_gauss_points
from app.figures.locking_mode_draw import draw_locking_mode
from app.figures.mapping_draw import draw_mapping
from app.figures.notations_draw import draw_notations
from app.figures.patch_draw import draw_patch
from app.figures.stress_draw import draw_stress_element

FIGURES: tuple[tuple[str, Callable[[], Figure]], ...] = (
    ("notations.svg", draw_notations),
    ("stress-element.svg", draw_stress_element),
    ("mapping.svg", draw_mapping),
    ("gauss-points.svg", draw_gauss_points),
    ("b-matrix.svg", draw_b_matrix),
    ("patch.svg", draw_patch),
    ("locking-mode.svg", draw_locking_mode),
)

FIGURE_FILES = tuple(name for name, _ in FIGURES)
