"""Closing step of the lecture: drawing the profiles and writing the files.

The figure and the table are measurements for the reader to look at,
never assertions. The drawing uses fixed settings (size, resolution,
font) and leaves out the timestamp and version a PNG would otherwise
carry. Every file is written under a temporary name and then renamed, so
a reader never finds half a file.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from matplotlib import rc_context
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from app.logging_setup import Logger
from app.report.profiles import Profile

PLOT_FILE = "linear-complexity.png"
TABLE_FILE = "known-bytes.csv"

# The picture's size in inches and the resolution it is saved at.
FIGURE_WIDTH_INCHES = 8
FIGURE_HEIGHT_INCHES = 4.5
FIGURE_DPI = 150
FIGURE_WIDTH_PIXELS = FIGURE_WIDTH_INCHES * FIGURE_DPI
FIGURE_HEIGHT_PIXELS = int(FIGURE_HEIGHT_INCHES * FIGURE_DPI)

# One colour-blind-safe colour, line width and dash per keystream: three
# of the lines lie on top of each other, so width and dash tell them apart.
_STYLES = (
    ("#D55E00", 2.4, "-"),
    ("#0072B2", 3.6, "-"),
    ("#009E73", 2.0, "-"),
    ("#CC79A7", 1.2, "-"),
)
_REFERENCE = "#555555"

# The font that ships with the plotting library, so two machines draw the
# same letters.
_RC = {"font.family": ["DejaVu Sans"]}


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


def draw_profile_figure(profiles: Sequence[Profile]) -> Figure:
    """Draws every profile against the bits read, with the line n / 2."""
    # A Figure on its own Agg canvas needs no display and no pyplot, so
    # there is no global figure to close afterwards.
    with rc_context(_RC):
        figure = Figure(
            figsize=(FIGURE_WIDTH_INCHES, FIGURE_HEIGHT_INCHES),
            dpi=FIGURE_DPI,
            layout="constrained",
        )
        FigureCanvasAgg(figure)
        axis = figure.add_subplot()
        bits = max((len(p.complexity) for p in profiles), default=0)
        # The reference first, so the measured lines are drawn over it.
        axis.plot(
            [0, bits], [0, bits / 2], "--", color=_REFERENCE, lw=1.2, label="n / 2"
        )
        for profile, (colour, width, dash) in zip(profiles, _STYLES, strict=False):
            axis.plot(
                range(1, len(profile.complexity) + 1),
                profile.complexity,
                dash,
                color=colour,
                lw=width,
                label=profile.label,
            )
        axis.set(
            title="Shortest LFSR that reproduces the first n bits of each keystream",
            xlabel="known keystream bits n",
            ylabel="length of the shortest register for the first n bits",
        )
        axis.grid(alpha=0.25)
        axis.legend(loc="upper left")
    return figure


def _save(figure: Figure, path: Path) -> None:
    """Saves `figure` to `path` as a PNG whatever the file's name ends in."""
    # Matplotlib stamps the PNG with its version unless told not to.
    figure.savefig(path, format="png", metadata={"Software": None})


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
    """Writes `text`, such as a CSV table, to `path`."""
    try:
        log.info("Writing table...", path=str(path))
        _replace_atomically(path, partial(_save_text, text))
    except Exception:
        log.exception("Writing table failed.", path=str(path))
        raise
    else:
        log.info("Writing table succeeded.", path=str(path))
