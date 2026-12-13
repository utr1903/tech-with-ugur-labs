"""Checks for the Vigenere cipher."""

from __future__ import annotations

import random

import pytest

from app.ciphers import shift
from app.ciphers.alphabet import to_letters, to_symbols
from app.ciphers.vigenere import decrypt, encrypt
from app.errors import CipherError


def test_published_vector() -> None:
    # Property: matches the textbook example ATTACKATDAWN / LEMON.
    c = encrypt(to_symbols("ATTACKATDAWN"), to_symbols("LEMON"), 26)
    assert to_letters(c) == "LXFOPVEFRNHR"


def test_round_trip_bytes_with_key_not_dividing_length() -> None:
    # Property: decrypt undoes encrypt when the key wraps mid-message.
    rng = random.Random(7)
    data = bytes(rng.randrange(256) for _ in range(512))
    key = tuple(rng.randrange(256) for _ in range(7))
    assert bytes(decrypt(encrypt(data, key, 256), key, 256)) == data


def test_empty_key_rejected() -> None:
    # Property: a key of length 0 is not a key.
    with pytest.raises(CipherError):
        encrypt((1,), (), 26)
    with pytest.raises(CipherError):
        decrypt((1,), (), 26)


def test_key_of_length_one_is_a_shift() -> None:
    # Property: with L = 1 Vigenere degenerates to the shift cipher.
    m = to_symbols("HELLOWORLD")
    assert encrypt(m, (5,), 26) == shift.encrypt(m, 5, 26)


def test_key_symbol_outside_alphabet_rejected() -> None:
    # Property: every key symbol must lie in 0..n-1.
    with pytest.raises(CipherError):
        encrypt((1,), (26,), 26)
