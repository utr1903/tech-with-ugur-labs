"""Checks for the capture file the relay writes and the attacks read."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import AttackError
from app.net.capture import append_capture, read_capture, start_capture


def test_capture_round_trip_keeps_order(tmp_path: Path) -> None:
    # Property: what the relay appends is what an attack reads, in order.
    start_capture(tmp_path, "caesar")
    append_capture(tmp_path, "caesar", "KHOOR")
    append_capture(tmp_path, "caesar", "ZRUOG")
    assert read_capture(tmp_path, "caesar") == ("KHOOR", "ZRUOG")


def test_capture_line_holds_only_the_ciphertext(tmp_path: Path) -> None:
    # Property: the file format is one {"ciphertext": ...} object per line.
    start_capture(tmp_path, "vigenere")
    append_capture(tmp_path, "vigenere", "ABC")
    assert (tmp_path / "vigenere.jsonl").read_text() == '{"ciphertext": "ABC"}\n'


def test_start_capture_truncates_the_old_session(tmp_path: Path) -> None:
    # Property: a new session replaces the previous capture of that cipher.
    start_capture(tmp_path, "caesar")
    append_capture(tmp_path, "caesar", "OLD")
    start_capture(tmp_path, "caesar")
    append_capture(tmp_path, "caesar", "NEW")
    assert read_capture(tmp_path, "caesar") == ("NEW",)


def test_read_capture_missing_names_the_send_step(tmp_path: Path) -> None:
    # Property: a missing capture tells the reader which step to run.
    with pytest.raises(AttackError, match="make substitution"):
        read_capture(tmp_path, "substitution")


def test_read_capture_empty_names_the_send_step(tmp_path: Path) -> None:
    # Property: a capture with no messages is as unusable as a missing one.
    start_capture(tmp_path, "caesar")
    with pytest.raises(AttackError, match="make caesar"):
        read_capture(tmp_path, "caesar")
