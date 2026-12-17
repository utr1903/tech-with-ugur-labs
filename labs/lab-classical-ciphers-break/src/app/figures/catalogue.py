"""Every figure of the README, once: its file name and how to draw it.

The `figures` command writes them all and the render test draws them
all, so both read this one list and cannot drift apart.
"""

from __future__ import annotations

from collections.abc import Callable

from matplotlib.figure import Figure

FIGURES: tuple[tuple[str, Callable[[], Figure]], ...] = ()

FIGURE_FILES = tuple(name for name, _ in FIGURES)
