"""Checks for the chain of offsets the send step reports."""

from __future__ import annotations

from app.commands.send_report import chain_end
from app.net.capture import Captured


def test_contiguous_frames_end_where_the_last_ends() -> None:
    # Property: offsets that follow each other give the end of the last frame.
    frames = (Captured(10, b"abc"), Captured(13, b"de"))
    assert chain_end(10, frames) == 15


def test_overlapping_frames_break_the_chain() -> None:
    # Property: a frame starting before the previous end is reported as no chain.
    assert chain_end(0, (Captured(0, b"abc"), Captured(2, b"de"))) is None


def test_a_gap_breaks_the_chain() -> None:
    # Property: a skipped byte is not "contiguous" either.
    assert chain_end(0, (Captured(0, b"abc"), Captured(4, b"de"))) is None


def test_a_wrong_first_offset_breaks_the_chain() -> None:
    # Property: the first frame must start at the session's start.
    assert chain_end(5, (Captured(0, b"abc"),)) is None


def test_no_frames_end_at_the_start() -> None:
    # Property: nothing sent leaves the end where the session began.
    assert chain_end(7, ()) == 7
