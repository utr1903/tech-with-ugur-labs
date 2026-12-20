"""Every figure of the README, once: its file name and how to draw it.

Used by the figures step of the lecture and by the render test, so both
read this one list and cannot drift apart. Figures stand in the order of
the lecture.
"""

from __future__ import annotations

from collections.abc import Callable

from matplotlib.figure import Figure

from app.figures.assembly_draw import draw_assembly
from app.figures.concepts import draw_weak_form
from app.figures.gauss_draw import draw_gauss_rules
from app.figures.reference_draw import draw_reference_element
from app.figures.shapes import draw_shape_functions

FIGURES: tuple[tuple[str, Callable[[], Figure]], ...] = (
    ("weak-form.svg", draw_weak_form),
    ("shape-functions.svg", draw_shape_functions),
    ("reference-element.svg", draw_reference_element),
    ("gauss-rules.svg", draw_gauss_rules),
    ("assembly.svg", draw_assembly),
)

FIGURE_FILES = tuple(name for name, _ in FIGURES)
