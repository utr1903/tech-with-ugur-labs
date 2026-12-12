"""Checks for the length-prefixed frames that carry every message."""

from __future__ import annotations

import io

import pytest

from app.errors import FrameError
from app.net.frames import MAX_FRAME, read_frame, write_frame


def test_frame_round_trip_and_clean_end() -> None:
    # Property: frames come back in order, then None at a clean end.
    stream = io.BytesIO()
    write_frame(stream, b"HELLO")
    write_frame(stream, b"")
    stream.seek(0)
    assert read_frame(stream) == b"HELLO"
    assert read_frame(stream) == b""
    assert read_frame(stream) is None


def test_length_prefix_is_four_bytes_big_endian() -> None:
    # Property: the wire format is a 4-byte big-endian length, then bytes.
    stream = io.BytesIO()
    write_frame(stream, b"ABC")
    assert stream.getvalue() == b"\x00\x00\x00\x03ABC"


def test_truncated_frame_raises() -> None:
    # Property: a length of 10 followed by 3 bytes is a FrameError.
    stream = io.BytesIO((10).to_bytes(4, "big") + b"abc")
    with pytest.raises(FrameError):
        read_frame(stream)


def test_truncated_length_raises() -> None:
    # Property: a stream ending inside the 4-byte length is a FrameError.
    with pytest.raises(FrameError):
        read_frame(io.BytesIO(b"\x00\x00"))


def test_oversized_length_raises() -> None:
    # Property: a length above MAX_FRAME is refused before any read.
    stream = io.BytesIO((MAX_FRAME + 1).to_bytes(4, "big"))
    with pytest.raises(FrameError):
        read_frame(stream)


def test_write_refuses_an_oversized_payload() -> None:
    # Property: the sender cannot produce a frame the receiver refuses.
    with pytest.raises(FrameError):
        write_frame(io.BytesIO(), bytes(MAX_FRAME + 1))
