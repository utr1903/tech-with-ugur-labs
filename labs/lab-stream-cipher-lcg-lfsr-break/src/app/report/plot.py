"""`make report`: writing a figure and a table to the output folder.

The report's files are measurements for the reader to look at, never
assertions. This module writes them so that a reader never finds half a
file: each is written under a temporary name and then renamed.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from app.logging_setup import Logger


def _replace_atomically(path: Path, write: Callable[[Path], None]) -> None:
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


def new_figure() -> Figure:
    """Returns an empty figure that can be saved without a display."""
    # A Figure on its own Agg canvas needs no display and no pyplot, so
    # there is no global figure to close afterwards.
    figure = Figure(figsize=(8, 4.5), dpi=150, layout="constrained")
    FigureCanvasAgg(figure)
    return figure


def _save(figure: Figure, path: Path) -> None:
    """Saves `figure` to `path` as a PNG whatever the file's name ends in."""
    figure.savefig(path, format="png")


def write_figure(figure: Figure, path: Path, *, log: Logger) -> None:
    """Saves `figure` to `path` as a PNG."""
    try:
        log.info("Writing figure...", path=str(path))
        _replace_atomically(path, partial(_save, figure))
    except Exception:
        log.exception("Writing figure failed.", path=str(path))
        raise
    else:
        log.info("Writing figure succeeded.", path=str(path))


def _save_text(text: str, path: Path) -> None:
    """Writes `text` to `path`."""
    path.write_text(text, encoding="utf-8")


def write_text(text: str, path: Path, *, log: Logger) -> None:
    """Writes `text`, such as a Markdown table, to `path`."""
    try:
        log.info("Writing table...", path=str(path))
        _replace_atomically(path, partial(_save_text, text))
    except Exception:
        log.exception("Writing table failed.", path=str(path))
        raise
    else:
        log.info("Writing table succeeded.", path=str(path))
