"""Checks for the two report files: the accuracy plot and the sweep table."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import ReportError
from app.logging_setup import Logger
from app.report.plot import write_sweep_plot, write_sweep_table
from app.report.sweep import SweepRow

_ROWS = tuple(SweepRow(t, min(1.0, 0.05 * t)) for t in range(2, 21))


def test_plot_and_table_are_written(tmp_path: Path, log: Logger) -> None:
    # Property: a real PNG and a table with its header row reach the folder.
    png, table = tmp_path / "out" / "plot.png", tmp_path / "out" / "sweep.md"
    write_sweep_plot(_ROWS, png, log=log)
    write_sweep_table(_ROWS, table, seed=4, log=log)
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    text = table.read_text()
    assert "| Messages sharing a pad | Bytes recovered |" in text
    assert "| 2 | 10.0% |" in text
    assert "| 20 | 100.0% |" in text


def test_table_names_the_seed_and_the_reused_pad(tmp_path: Path, log: Logger) -> None:
    # Property: the one-line caption states the seed and that one pad was reused.
    table = tmp_path / "sweep.md"
    write_sweep_table(_ROWS, table, seed=4, log=log)
    first = table.read_text().splitlines()[0]
    assert "seed 4" in first
    assert "one pad" in first


def test_files_leave_no_temporary_file_behind(tmp_path: Path, log: Logger) -> None:
    # Property: the replace is complete, so only the finished files remain.
    write_sweep_table(_ROWS, tmp_path / "sweep.md", seed=1, log=log)
    write_sweep_plot(_ROWS, tmp_path / "plot.png", log=log)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["plot.png", "sweep.md"]


def test_nothing_to_report_is_refused(tmp_path: Path, log: Logger) -> None:
    # Property: no rows is an error, not an empty picture or table.
    with pytest.raises(ReportError):
        write_sweep_plot((), tmp_path / "plot.png", log=log)
    with pytest.raises(ReportError):
        write_sweep_table((), tmp_path / "sweep.md", seed=1, log=log)
    assert list(tmp_path.iterdir()) == []
