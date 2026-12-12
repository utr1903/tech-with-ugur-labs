"""Checks for the monoalphabetic substitution cipher."""

from __future__ import annotations

import random

import pytest

from app.ciphers.alphabet import to_letters, to_symbols
from app.ciphers.substitution import decrypt, encrypt, invert
from app.errors import CipherError

REVERSED = tuple(range(25, -1, -1))


def test_round_trip_with_reversed_alphabet() -> None:
    # Property: pi = reversal maps ABC to ZYX and decrypt restores it.
    c = encrypt(to_symbols("ABC"), REVERSED)
    assert to_letters(c) == "ZYX"
    assert to_letters(decrypt(c, REVERSED)) == "ABC"


def test_invert_composes_to_identity() -> None:
    # Property: pi^-1(pi(x)) = x and pi(pi^-1(x)) = x for all x.
    pi = list(range(26))
    random.Random(3).shuffle(pi)
    inverse = invert(pi)
    assert tuple(inverse[pi[x]] for x in range(26)) == tuple(range(26))
    assert tuple(pi[inverse[x]] for x in range(26)) == tuple(range(26))


def test_non_permutation_rejected() -> None:
    # Property: a repeated image or a short table is not a permutation.
    with pytest.raises(CipherError):
        encrypt((0,), (0, 0, 1))
    with pytest.raises(CipherError):
        invert((0, 1, 5))
    with pytest.raises(CipherError):
        decrypt((0,), ())


def test_symbol_outside_table_rejected() -> None:
    # Property: a symbol the table does not cover is refused.
    with pytest.raises(CipherError):
        encrypt((3,), (0, 1, 2))
