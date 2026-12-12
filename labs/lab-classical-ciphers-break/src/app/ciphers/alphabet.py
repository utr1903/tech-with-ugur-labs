"""Symbols as numbers in Z_n, the foundation of every cipher in the lecture.

Lecture: the notation table (letters are Z_26, bytes are Z_256). A
cipher works on numbers, not characters. This module converts text
to symbols 0..n-1 and back, and checks that symbols fit the alphabet.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.errors import CipherError

# |Z_26|: the Latin letters A..Z.
LETTERS = 26

# |Z_256|: every possible byte, used for files and network frames.
BYTES = 256

_FIRST = ord("A")


def normalise(text: str) -> str:
    """Upper-cases `text` and drops everything that is not A-Z."""
    # Fold case first so "a" and "A" count as the same letter.
    upper = text.upper()
    # Keep only A-Z: spaces, digits and punctuation carry no symbol.
    return "".join(ch for ch in upper if "A" <= ch <= "Z")


def to_symbols(letters: str) -> tuple[int, ...]:
    """Maps the letters A..Z to the symbols 0..25 (A=0, Z=25)."""
    # Reject anything outside A-Z so a typo cannot become a wrong symbol.
    if any(not ("A" <= ch <= "Z") for ch in letters):
        raise CipherError("to_symbols accepts only the upper-case letters A-Z")
    # symbol = ord(letter) - ord("A")
    return tuple(ord(ch) - _FIRST for ch in letters)


def to_letters(symbols: Sequence[int]) -> str:
    """Maps the symbols 0..25 back to the letters A..Z."""
    # Validate first: chr() would happily produce non-letters.
    check_symbols(symbols, LETTERS)
    # letter = chr(symbol + ord("A"))
    return "".join(chr(s + _FIRST) for s in symbols)


def check_symbols(symbols: Sequence[int], n: int) -> None:
    """Raises `CipherError` unless every symbol lies in 0..n-1."""
    # A cipher over Z_n needs at least one symbol in its alphabet.
    if n <= 0:
        raise CipherError(f"alphabet size must be positive, got {n}")
    # 0 <= s < n for every symbol s, so arithmetic mod n is well defined.
    bad = next((s for s in symbols if not 0 <= s < n), None)
    if bad is not None:
        raise CipherError(f"symbol {bad} is outside 0..{n - 1}")
