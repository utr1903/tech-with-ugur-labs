"""Checks for the capture file the relay writes and the attacks read."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.errors import FrameError
from app.net.capture import Captured, append_capture, read_capture, start_capture


def test_capture_round_trips_raw_bytes_in_order(tmp_path: Path) -> None:
    # Property: what the relay appends is what an attack reads, byte for
    # byte, NUL and newline included, in the order sent.
    frames = (Captured(0, b"\x00\x0a\xff"), Captured(3, b"\x0a\x0a"))
    start_capture(tmp_path, "lcg")
    for frame in frames:
        append_capture(tmp_path, "lcg", frame)
    assert read_capture(tmp_path, "lcg") == frames


def test_capture_line_holds_only_offset_and_ciphertext(tmp_path: Path) -> None:
    # Property: one {"ciphertext": hex, "offset": n} object per line.
    start_capture(tmp_path, "lfsr")
    append_capture(tmp_path, "lfsr", Captured(0, b"\x00\x0a"))
    line = (tmp_path / "lfsr.jsonl").read_text()
    assert line.endswith("\n") and line.count("\n") == 1
    assert json.loads(line) == {"ciphertext": "000a", "offset": 0}


def test_start_capture_truncates_the_old_session(tmp_path: Path) -> None:
    # Property: a new session replaces the previous capture of that name.
    start_capture(tmp_path, "lcg")
    append_capture(tmp_path, "lcg", Captured(0, b"old"))
    start_capture(tmp_path, "lcg")
    append_capture(tmp_path, "lcg", Captured(0, b"new"))
    assert read_capture(tmp_path, "lcg") == (Captured(0, b"new"),)


def test_read_capture_missing_names_the_send_step(tmp_path: Path) -> None:
    # Property: a missing capture tells the reader which step to run.
    with pytest.raises(FrameError, match="make lfsr"):
        read_capture(tmp_path, "lfsr")


def test_read_capture_empty_names_the_send_step(tmp_path: Path) -> None:
    # Property: a capture with no messages is as unusable as a missing one.
    start_capture(tmp_path, "lcg")
    with pytest.raises(FrameError, match="make lcg"):
        read_capture(tmp_path, "lcg")


@pytest.mark.parametrize(
    "line",
    ['{"ciphertext": "zz", "offset": 0}', '{"offset": 0}', '{"ciphertext": "00"}', "["],
)
def test_read_capture_damaged_names_the_send_step(tmp_path: Path, line: str) -> None:
    # Property: a line that is not hex plus an integer offset is refused.
    (tmp_path / "lcg.jsonl").write_text(line + "\n")
    with pytest.raises(FrameError, match="make lcg"):
        read_capture(tmp_path, "lcg")
