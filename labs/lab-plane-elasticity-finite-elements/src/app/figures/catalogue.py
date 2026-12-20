"""Every figure of the README, once: its file name and how to draw it.

Used by the figures step of the lecture and by the render test, so both
read this one list and cannot drift apart. Figures stand in the order of
the lecture; the list is filled in as the lecture's steps are written.
"""

from __future__ import annotations

from collections.abc import Callable

from matplotlib.figure import Figure

FIGURES: tuple[tuple[str, Callable[[], Figure]], ...] = ()

FIGURE_FILES = tuple(name for name, _ in FIGURES)
