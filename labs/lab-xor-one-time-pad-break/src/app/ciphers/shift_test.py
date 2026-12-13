"""Checks for the shift (Caesar) cipher."""

from __future__ import annotations

import codecs

import pytest

from app.ciphers.alphabet import to_letters, to_symbols
from app.ciphers.shift import decrypt, encrypt
from app.errors import CipherError


def test_shift_13_matches_rot13_codec() -> None:
    # Property: shift by 13 over 26 letters is exactly ROT13.
    text = "ATTACKATDAWN"
    assert to_letters(encrypt(to_symbols(text), 13, 26)) == codecs.encode(text, "rot13")


def test_shift_round_trips_on_bytes() -> None:
    # Property: decrypt undoes encrypt for every byte value, n = 256.
    data = bytes(range(256))
    assert bytes(decrypt(encrypt(data, 200, 256), 200, 256)) == data


def test_shift_rejects_symbol_outside_alphabet() -> None:
    # Property: a symbol >= n is refused rather than silently wrapped.
    with pytest.raises(CipherError):
        encrypt((26,), 1, 26)


def test_shift_rejects_key_outside_alphabet() -> None:
    # Property: the key must itself be a symbol of Z_n.
    with pytest.raises(CipherError):
        encrypt((1,), 26, 26)
    with pytest.raises(CipherError):
        decrypt((1,), -1, 26)


def test_shift_rejects_empty_alphabet() -> None:
    # Property: n must be positive.
    with pytest.raises(CipherError):
        encrypt((), 0, 0)


def test_key_zero_is_identity() -> None:
    # Property: shifting by 0 leaves the message unchanged.
    assert encrypt((3, 4, 5), 0, 26) == (3, 4, 5)
