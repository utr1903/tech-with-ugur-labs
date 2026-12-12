"""`make report`: writing the index plot and the sweep table.

The plot shows the lecture's claim that a longer Vigenere key flattens
the index of coincidence towards 1/26; the table shows how much traffic
each break needs. Both are measurements to read, never assertions.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from app.ciphers.alphabet import LETTERS
from app.errors import ReportError
from app.logging_setup import Logger
from app.report.sweep import ATTACKS, SweepRow
from app.verify.theory import IndexPoint

# Colour-blind-safe pair for the two series; greys for the two references.
_MEASURED, _FORMULA, _REFERENCE = "#0072B2", "#D55E00", "#555555"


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


def _draw(points: Sequence[IndexPoint], english_index: float) -> Figure:
    """Draws measured and predicted index against key length, with references."""
    # A Figure on its own Agg canvas needs no display and no pyplot, so
    # there is no global figure to close afterwards.
    figure = Figure(figsize=(7, 4), dpi=150, layout="constrained")
    FigureCanvasAgg(figure)
    axis = figure.add_subplot()
    periods = [p.period for p in points]
    axis.plot(
        periods,
        [p.measured for p in points],
        "o-",
        color=_MEASURED,
        label="measured on this session's text (mean over random keys)",
    )
    axis.plot(
        periods,
        [p.expected for p in points],
        "s--",
        color=_FORMULA,
        label="formula",
    )
    # The two limits the index moves between: English, and random text at 1/26.
    axis.axhline(
        english_index,
        color=_REFERENCE,
        linestyle=":",
        label="English (statistics text)",
    )
    axis.axhline(
        1 / LETTERS, color=_REFERENCE, linestyle="-.", label="random text, 1/26"
    )
    # Key lengths double, so a base-2 axis spaces them evenly.
    axis.set_xscale("log", base=2)
    axis.set_xticks(periods, [str(p) for p in periods])
    axis.minorticks_off()
    axis.set(
        title="A longer Vigenere key flattens the index of coincidence",
        xlabel="Key length (letters)",
        ylabel="Index of coincidence",
    )
    axis.grid(alpha=0.25)
    axis.legend(fontsize=8, loc="center right")
    return figure


def _save(figure: Figure, path: Path) -> None:
    """Saves `figure` to `path` as a PNG whatever the file's name ends in."""
    figure.savefig(path, format="png")


def write_index_plot(
    points: Sequence[IndexPoint], english_index: float, path: Path, *, log: Logger
) -> None:
    """Saves the index-against-key-length plot to `path` as a PNG."""
    # Nothing to draw is a failed experiment, not an empty picture.
    if not points:
        raise ReportError("the index experiment has no points to plot")
    try:
        log.info("Writing index plot...", path=str(path), points=len(points))
        figure = _draw(points, english_index)
        _replace_atomically(path, lambda temporary: _save(figure, temporary))
    except Exception:
        log.exception("Writing index plot failed.", path=str(path))
        raise
    else:
        log.info("Writing index plot succeeded.", path=str(path))


def _table(rows: Sequence[SweepRow], seed: int, key_length: int) -> str:
    """Formats the sweep as Markdown: a caption, one row per size, a footer."""
    # One table row per session size, one column per attack.
    sizes = sorted({r.letters for r in rows})
    found = {(r.attack, r.letters): r.accuracy for r in rows}
    lines = [
        f"Letters recovered correctly, by attack and traffic captured "
        f"(seed {seed}, Vigenere key length {key_length}).",
        "",
        "| Letters captured | Caesar | Substitution | Vigenere |",
        "|---:|---:|---:|---:|",
    ]
    for size in sizes:
        cells = (f"{found[(attack, size)] * 100:.1f}%" for attack in ATTACKS)
        lines.append(f"| {size} | " + " | ".join(cells) + " |")
    lines += ["", "These are measurements from one run, reported and not asserted."]
    return "\n".join(lines) + "\n"


def _save_text(text: str, path: Path) -> None:
    """Writes `text` to `path`."""
    path.write_text(text, encoding="utf-8")


def write_sweep_table(
    rows: Sequence[SweepRow],
    path: Path,
    *,
    seed: int,
    key_length: int,
    log: Logger,
) -> None:
    """Writes the sweep as a Markdown table to `path`."""
    if not rows:
        raise ReportError("the sweep has no rows to write")
    try:
        log.info("Writing sweep table...", path=str(path), rows=len(rows))
        text = _table(rows, seed, key_length)
        _replace_atomically(path, partial(_save_text, text))
    except Exception:
        log.exception("Writing sweep table failed.", path=str(path))
        raise
    else:
        log.info("Writing sweep table succeeded.", path=str(path))
