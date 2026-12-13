"""`make report`: writing the accuracy plot and the sweep table.

The plot shows the lecture's claim that the more messages share one
pad, the better every column reads as English; the table gives the same
numbers to read. Both are measurements, never assertions.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from app.errors import ReportError
from app.logging_setup import Logger
from app.report.sweep import SweepRow

PLOT_FILE = "accuracy-vs-messages.png"
TABLE_FILE = "sweep.md"

# Colour-blind-safe blue for the one line.
_LINE = "#0072B2"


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


def _draw(rows: Sequence[SweepRow]) -> Figure:
    """Draws the share of bytes recovered against the messages sharing a pad."""
    # A Figure on its own Agg canvas needs no display and no pyplot, so
    # there is no global figure to close afterwards.
    figure = Figure(figsize=(8, 4.5), dpi=150, layout="constrained")
    FigureCanvasAgg(figure)
    axis = figure.add_subplot()
    counts = [r.messages for r in rows]
    axis.plot(counts, [r.accuracy for r in rows], "o-", color=_LINE)
    # Whole messages only, and a share from none to all of the bytes.
    axis.set_xticks(counts)
    axis.set_ylim(0, 1)
    axis.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axis.set(
        title="The more messages share one pad, the more of them Eve reads",
        xlabel="Messages encrypted with the same pad",
        ylabel="Bytes recovered",
    )
    axis.grid(alpha=0.25)
    return figure


def _save(figure: Figure, path: Path) -> None:
    """Saves `figure` to `path` as a PNG whatever the file's name ends in."""
    figure.savefig(path, format="png")


def write_sweep_plot(rows: Sequence[SweepRow], path: Path, *, log: Logger) -> None:
    """Saves the accuracy-against-messages plot to `path` as a PNG."""
    # Nothing to draw is a failed experiment, not an empty picture.
    if not rows:
        raise ReportError("the sweep has no rows to plot")
    try:
        log.info("Writing sweep plot...", path=str(path), rows=len(rows))
        figure = _draw(rows)
        _replace_atomically(path, partial(_save, figure))
    except Exception:
        log.exception("Writing sweep plot failed.", path=str(path))
        raise
    else:
        log.info("Writing sweep plot succeeded.", path=str(path))


def _table(rows: Sequence[SweepRow], seed: int) -> str:
    """Formats the sweep as Markdown: a caption, a header, one row per count."""
    lines = [
        f"Bytes recovered by the column solve (seed {seed}); "
        "one pad was reused for all messages.",
        "",
        "| Messages sharing a pad | Bytes recovered |",
        "|---:|---:|",
    ]
    lines += [f"| {r.messages} | {r.accuracy * 100:.1f}% |" for r in rows]
    return "\n".join(lines) + "\n"


def _save_text(text: str, path: Path) -> None:
    """Writes `text` to `path`."""
    path.write_text(text, encoding="utf-8")


def write_sweep_table(
    rows: Sequence[SweepRow], path: Path, *, seed: int, log: Logger
) -> None:
    """Writes the sweep as a Markdown table to `path`."""
    if not rows:
        raise ReportError("the sweep has no rows to write")
    try:
        log.info("Writing sweep table...", path=str(path), rows=len(rows))
        _replace_atomically(path, partial(_save_text, _table(rows, seed)))
    except Exception:
        log.exception("Writing sweep table failed.", path=str(path))
        raise
    else:
        log.info("Writing sweep table succeeded.", path=str(path))
