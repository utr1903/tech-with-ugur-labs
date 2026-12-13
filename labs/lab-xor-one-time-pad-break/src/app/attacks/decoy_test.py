"""Checks for the decoy key: any ciphertext can be made to read as any message."""

from __future__ import annotations

import pytest

from app.attacks.decoy import DECOY_TEXT, decoy_key, fit
from app.xor.core import xor_bytes


def test_the_decoy_text_is_plain_ascii_and_long_enough() -> None:
    # Property: the sentence is harmless text, at least 40 bytes of ASCII.
    assert DECOY_TEXT.isascii() and len(DECOY_TEXT) >= 40
    assert all(0x20 <= b < 0x7F for b in DECOY_TEXT)


@pytest.mark.parametrize("extra", [-30, -1, 0, 1, 7, 200])
def test_fit_gives_exactly_the_length_asked_for(extra: int) -> None:
    # Property: shorter and longer than the sentence, the length is exact
    # and the text is the sentence repeated with one space between copies.
    length = len(DECOY_TEXT) + extra
    fitted = fit(DECOY_TEXT, length)
    assert len(fitted) == length
    repeated = (DECOY_TEXT + b" ") * (length // len(DECOY_TEXT) + 2)
    assert fitted == repeated[:length]


def test_fit_of_zero_is_empty() -> None:
    # Property: a message of no bytes has an empty decoy.
    assert fit(DECOY_TEXT, 0) == b""


@pytest.mark.parametrize("extra", [-30, 0, 90])
def test_the_decoy_key_opens_any_ciphertext_to_the_decoy(extra: int) -> None:
    # Property: c XOR k' = m' for every ciphertext and every decoy of its length.
    ciphertext = bytes(range(256))[: len(DECOY_TEXT) + extra]
    decoy = fit(DECOY_TEXT, len(ciphertext))
    key = decoy_key(ciphertext, decoy)
    assert xor_bytes(ciphertext, key) == decoy
