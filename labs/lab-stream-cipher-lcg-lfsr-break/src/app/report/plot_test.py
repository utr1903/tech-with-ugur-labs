"""Checks for writing the report's figure and table."""

from __future__ import annotations

from pathlib import Path

from app.logging_setup import Logger
from app.report.plot import new_figure, write_figure, write_text


def test_a_figure_is_written_as_png(tmp_path: Path, log: Logger) -> None:
    # Property: a real PNG reaches a folder that did not exist yet.
    figure = new_figure()
    figure.add_subplot().plot([0, 1, 2], [0, 1, 4])
    path = tmp_path / "out" / "plot.png"
    write_figure(figure, path, log=log)
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_a_table_is_written_as_given(tmp_path: Path, log: Logger) -> None:
    # Property: the text arrives byte for byte.
    text = "| a | b |\n|---:|---:|\n| 1 | 2 |\n"
    write_text(text, tmp_path / "table.md", log=log)
    assert (tmp_path / "table.md").read_text() == text


def test_files_leave_no_temporary_file_behind(tmp_path: Path, log: Logger) -> None:
    # Property: the replace is complete, so only the finished files remain.
    write_text("x\n", tmp_path / "table.md", log=log)
    write_figure(new_figure(), tmp_path / "plot.png", log=log)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["plot.png", "table.md"]
