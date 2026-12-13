"""Checks for the session messages: hello, message frame and receipt."""

from __future__ import annotations

import pytest

from app.errors import FrameError
from app.keys.messages import SESSIONS
from app.net.protocol import (
    encode_hello,
    encode_message,
    encode_receipt,
    parse_hello,
    parse_message,
    parse_receipt,
)


@pytest.mark.parametrize("session", SESSIONS)
def test_hello_round_trips_for_every_session(session: str) -> None:
    # Property: the session named in a hello is the one parsed back.
    assert parse_hello(encode_hello(session)) == session


@pytest.mark.parametrize(
    "payload",
    [b"not json", b"[]", b'{"session": "repeat"}', b'{"other": 1}', b"\xff\xfe"],
)
def test_hello_rejects_anything_but_a_known_session(payload: bytes) -> None:
    # Property: a hello that names no wire session is a FrameError.
    with pytest.raises(FrameError):
        parse_hello(payload)


@pytest.mark.parametrize("offset", [0, 1, 2047, 2**32 - 1])
def test_message_round_trips_any_bytes_at_any_offset(offset: int) -> None:
    # Property: offset and ciphertext come back unchanged, 0x00 and 0x0a included.
    ciphertext = bytes([0x00, 0x0A, 0xFF, 0x41])
    assert parse_message(encode_message(offset, ciphertext)) == (offset, ciphertext)


def test_message_frame_puts_the_offset_first_in_big_endian() -> None:
    # Property: 4 bytes of offset, most significant first, then the ciphertext.
    assert encode_message(258, b"\xab") == b"\x00\x00\x01\x02\xab"


@pytest.mark.parametrize("payload", [b"", b"\x00", b"\x00\x00\x00\x00"])
def test_message_shorter_than_five_bytes_is_refused(payload: bytes) -> None:
    # Property: a frame without an offset and at least one byte is a FrameError.
    with pytest.raises(FrameError):
        parse_message(payload)


@pytest.mark.parametrize(
    ("offset", "ciphertext"), [(-1, b"a"), (2**32, b"a"), (0, b"")]
)
def test_message_that_cannot_be_framed_is_refused(
    offset: int, ciphertext: bytes
) -> None:
    # Property: an offset outside 4 bytes, or nothing to send, never leaves.
    with pytest.raises(FrameError):
        encode_message(offset, ciphertext)


def test_receipt_round_trips() -> None:
    # Property: the receipt carries the two counts unchanged.
    assert parse_receipt(encode_receipt(10, 9)) == (10, 9)


@pytest.mark.parametrize(
    "payload",
    [b"nope", b"{}", b'{"received": "x", "matched": 1}', b'{"received": true}'],
)
def test_receipt_rejects_malformed_payloads(payload: bytes) -> None:
    # Property: a malformed receipt is a FrameError, not a crash.
    with pytest.raises(FrameError):
        parse_receipt(payload)
