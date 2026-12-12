"""Checks for the session messages: hello, ciphertext and receipt."""

from __future__ import annotations

import pytest

from app.errors import FrameError
from app.net.protocol import (
    CIPHERS,
    check_ciphertext,
    encode_hello,
    encode_receipt,
    parse_hello,
    parse_receipt,
)


@pytest.mark.parametrize("cipher", CIPHERS)
def test_hello_round_trips_for_every_cipher(cipher: str) -> None:
    # Property: the cipher named in a hello is the one parsed back.
    assert parse_hello(encode_hello(cipher)) == cipher


@pytest.mark.parametrize(
    "payload",
    [b"not json", b"[]", b'{"cipher": "rot13"}', b'{"other": 1}', b"\xff\xfe"],
)
def test_hello_rejects_anything_but_a_known_cipher(payload: bytes) -> None:
    # Property: a hello that is not a known cipher is a FrameError.
    with pytest.raises(FrameError):
        parse_hello(payload)


def test_ciphertext_accepts_upper_case_letters() -> None:
    # Property: A-Z bytes become the ciphertext text.
    assert check_ciphertext(b"HELLOWORLD") == "HELLOWORLD"


@pytest.mark.parametrize("payload", [b"hello", b"AB CD", b"AB1", b"", b"\xc3\x84"])
def test_ciphertext_rejects_everything_but_upper_case(payload: bytes) -> None:
    # Property: a message frame holds only A-Z, never anything else.
    with pytest.raises(FrameError):
        check_ciphertext(payload)


def test_receipt_round_trips() -> None:
    # Property: the receipt carries the two counts unchanged.
    assert parse_receipt(encode_receipt(20, 18)) == (20, 18)


@pytest.mark.parametrize(
    "payload",
    [b"nope", b"{}", b'{"received": "x", "matched": 1}', b'{"received": 1}'],
)
def test_receipt_rejects_malformed_payloads(payload: bytes) -> None:
    # Property: a malformed receipt is a FrameError, not a crash.
    with pytest.raises(FrameError):
        parse_receipt(payload)
