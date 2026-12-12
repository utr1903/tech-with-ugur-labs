"""Checks for the alphabet helpers."""

from __future__ import annotations

import pytest

from app.ciphers.alphabet import (
    BYTES,
    LETTERS,
    check_symbols,
    normalise,
    to_letters,
    to_symbols,
)
from app.errors import CipherError


def test_normalise_keeps_only_upper_case_letters() -> None:
    # Property: case is folded and everything but A-Z is dropped.
    assert normalise("Attack, at dawn! 42") == "ATTACKATDAWN"


def test_symbols_round_trip() -> None:
    # Property: letters -> symbols -> letters is the identity, A=0, Z=25.
    assert to_letters(to_symbols("LEMON")) == "LEMON"
    assert to_symbols("AZ") == (0, 25)


def test_alphabet_sizes() -> None:
    # Property: the two alphabets the lecture uses have sizes 26 and 256.
    assert (LETTERS, BYTES) == (26, 256)


def test_to_symbols_rejects_non_letters() -> None:
    # Property: only A-Z convert; anything else is a CipherError.
    with pytest.raises(CipherError):
        to_symbols("ab")


def test_check_symbols_rejects_values_outside_the_alphabet() -> None:
    # Property: symbols must lie in 0..n-1, negatives included.
    check_symbols((0, 25), 26)
    with pytest.raises(CipherError):
        check_symbols((-1,), 26)
    with pytest.raises(CipherError):
        check_symbols((26,), 26)
