"""Checks for writing the report's figure and table."""

from __future__ import annotations

import struct
from pathlib import Path

from app.keys.testing_entropy import make_entropy
from app.logging_setup import Logger
from app.report.plot import (
    FIGURE_HEIGHT_PIXELS,
    FIGURE_WIDTH_PIXELS,
    draw_profile_figure,
    write_figure,
    write_text,
)
from app.report.profiles import draw_profiles


def test_the_profile_figure_is_written_as_a_png_of_the_fixed_size(
    tmp_path: Path, log: Logger
) -> None:
    # Property: a real PNG of the fixed width and height reaches a new folder.
    profiles = draw_profiles(make_entropy("plot"), 256)
    path = tmp_path / "out" / "plot.png"
    write_figure(draw_profile_figure(profiles), path, log=log)
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (FIGURE_WIDTH_PIXELS, FIGURE_HEIGHT_PIXELS)


def test_the_png_carries_no_time_or_software_text(tmp_path: Path, log: Logger) -> None:
    # Property: nothing but the pixels differs between two drawings of one input.
    profiles = draw_profiles(make_entropy("meta"), 128)
    path = tmp_path / "plot.png"
    write_figure(draw_profile_figure(profiles), path, log=log)
    data = path.read_bytes()
    assert b"tEXt" not in data
    assert b"Software" not in data
    assert b"Creation" not in data


def test_a_table_is_written_as_given(tmp_path: Path, log: Logger) -> None:
    # Property: the text arrives byte for byte.
    text = "a,b\n1,2\n"
    write_text(text, tmp_path / "table.csv", log=log)
    assert (tmp_path / "table.csv").read_text() == text


def test_files_leave_no_temporary_file_behind(tmp_path: Path, log: Logger) -> None:
    # Property: the replace is complete, so only the finished files remain.
    write_text("x\n", tmp_path / "table.csv", log=log)
    profiles = draw_profiles(make_entropy("tmp"), 128)
    write_figure(draw_profile_figure(profiles), tmp_path / "plot.png", log=log)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["plot.png", "table.csv"]
