"""Checks for the two report files: the index plot and the sweep table."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import ReportError
from app.logging_setup import Logger
from app.report.plot import _draw, write_index_plot, write_sweep_table
from app.report.sweep import SweepRow
from app.verify.theory import IndexPoint

_POINTS = tuple(
    IndexPoint(p, 0.0385 + 0.028 / p, 0.0385 + 0.028 / p + 0.001)
    for p in (1, 2, 4, 8, 16)
)
_ROWS = (
    SweepRow("caesar", 50, 1.0),
    SweepRow("substitution", 50, 0.0),
    SweepRow("vigenere", 50, 0.123),
    SweepRow("caesar", 100, 1.0),
    SweepRow("substitution", 100, 0.5),
    SweepRow("vigenere", 100, 0.9),
)


def test_plot_and_table_are_written(tmp_path: Path, log: Logger) -> None:
    # Property: a real PNG and a table with its header row reach the folder.
    png, table = tmp_path / "out" / "plot.png", tmp_path / "out" / "sweep.md"
    write_index_plot(_POINTS, 0.0654, png, log=log)
    write_sweep_table(_ROWS, table, seed=4, key_length=7, log=log)
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    text = table.read_text()
    assert "| Letters captured | Caesar | Substitution | Vigenere |" in text
    assert "| 100 | 100.0% | 50.0% | 90.0% |" in text
    assert "| 50 | 100.0% | 0.0% | 12.3% |" in text


def test_english_reference_line_is_named_after_its_source() -> None:
    # Property: the legend says the English line is the statistics text's index.
    legend = _draw(_POINTS, 0.0654).axes[0].get_legend()
    assert legend is not None
    labels = [text.get_text() for text in legend.get_texts()]
    assert "English (statistics text)" in labels


def test_table_names_the_seed_and_says_it_is_not_asserted(
    tmp_path: Path, log: Logger
) -> None:
    # Property: the caption names seed and key length; the footer disclaims.
    table = tmp_path / "sweep.md"
    write_sweep_table(_ROWS, table, seed=4, key_length=7, log=log)
    lines = table.read_text().splitlines()
    assert "seed 4" in lines[0]
    assert "key length 7" in lines[0]
    assert "one run" in lines[-1]
    assert "not asserted" in lines[-1]


def test_table_leaves_no_temporary_file_behind(tmp_path: Path, log: Logger) -> None:
    # Property: the replace is complete, so only the finished file remains.
    write_sweep_table(_ROWS, tmp_path / "sweep.md", seed=1, key_length=5, log=log)
    assert [p.name for p in tmp_path.iterdir()] == ["sweep.md"]


def test_plot_without_points_is_refused(tmp_path: Path, log: Logger) -> None:
    # Property: nothing to draw is an error, not an empty picture.
    with pytest.raises(ReportError):
        write_index_plot((), 0.0654, tmp_path / "plot.png", log=log)
    assert not (tmp_path / "plot.png").exists()
