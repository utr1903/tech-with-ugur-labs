"""Figures: writing them as SVG files that come out the same on every run.

Used by every figure of the lecture. Two drawings of one figure give
identical bytes: the date matplotlib would record is left out, the ids
it would salt at random are salted with the file's name, and the
letters are drawn as paths in the font that ships with matplotlib, so
no viewer substitutes its own. The background is opaque white, so a
figure stays readable on a dark page.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from pathlib import Path

from matplotlib import rc_context
from matplotlib.backends.backend_svg import FigureCanvasSVG
from matplotlib.figure import Figure
from matplotlib.typing import RcKeyType

from app.logging_setup import Logger

FIGURE_RC: dict[RcKeyType, object] = {
    "font.family": ["DejaVu Sans"],
    "font.monospace": ["DejaVu Sans Mono"],
    "mathtext.fontset": "dejavusans",
    "svg.fonttype": "path",
}


def new_figure(width_inches: float, height_inches: float) -> Figure:
    """Returns an empty figure with a white background on an SVG canvas."""
    with rc_context(FIGURE_RC):
        figure = Figure(figsize=(width_inches, height_inches), facecolor="white")
        FigureCanvasSVG(figure)
    return figure


def replace_atomically(path: Path, write: Callable[[Path], None]) -> None:
    """Writes through a temporary name, then renames, so no half file is left."""
    # The temporary file sits in the same folder so the rename cannot
    # cross a filesystem, which would make it a copy.
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        write(temporary)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _save(figure: Figure, salt: str, path: Path) -> None:
    """Saves `figure` to `path` as SVG with fixed ids and no date."""
    rc: dict[RcKeyType, object] = {**FIGURE_RC, "svg.hashsalt": salt}
    with rc_context(rc):
        figure.savefig(path, format="svg", facecolor="white", metadata={"Date": None})


def write_svg(figure: Figure, path: Path, *, log: Logger) -> None:
    """Saves `figure` to `path` as a byte-stable SVG."""
    try:
        log.info("Writing figure...", path=str(path))
        replace_atomically(path, partial(_save, figure, path.stem))
    except Exception:
        log.exception("Writing figure failed.", path=str(path))
        raise
    else:
        log.info("Writing figure succeeded.", path=str(path))
