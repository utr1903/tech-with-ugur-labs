"""The hand examples the figures draw, computed by the lab's own ciphers.

The inputs are the post's and MATHS.md's worked examples: ROT13 on
ATTACKATDAWN, and ATTACKATDAWN under the key LEMON. The substitution
uses the key the README's own run draws from SEED 1, because the worked
example there (the reversed alphabet) is not shuffled. Every letter a
figure shows beyond these inputs comes from the cipher modules, never
from typed values.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.ciphers import shift, substitution, vigenere
from app.ciphers.alphabet import LETTERS, to_letters, to_symbols
from app.keys.generate import generate_keys

# ROT13 (MATHS.md section 2).
CAESAR_TEXT = "ATTACKATDAWN"
CAESAR_KEY = 13
# The start of the README's substitution run, under the key of SEED 1.
SUBSTITUTION_TEXT = "HATASSOON"
SUBSTITUTION_SEED = 1
# The textbook pair (MATHS.md section 4).
VIGENERE_TEXT = "ATTACKATDAWN"
VIGENERE_KEY = "LEMON"

_ALPHABET = tuple(range(LETTERS))


@dataclass(frozen=True)
class Lookup:
    """A lookup table A..Z -> cipher[j], and one message encrypted by it."""

    plain: str
    cipher: str
    message: str
    encrypted: str


def caesar_lookup(text: str, k: int) -> Lookup:
    """Returns the shift-k table and `text` encrypted by it."""
    # The table is the shift applied to every letter A..Z.
    cipher = shift.encrypt(_ALPHABET, k, LETTERS)
    encrypted = shift.encrypt(to_symbols(text), k, LETTERS)
    return Lookup(
        to_letters(_ALPHABET), to_letters(cipher), text, to_letters(encrypted)
    )


def substitution_lookup(text: str, seed: int) -> Lookup:
    """Returns the substitution table of `seed` and `text` encrypted by it."""
    pi = generate_keys(seed).substitution
    # The table is pi applied to every letter A..Z, which is pi itself.
    cipher = substitution.encrypt(_ALPHABET, pi)
    encrypted = substitution.encrypt(to_symbols(text), pi)
    return Lookup(
        to_letters(_ALPHABET), to_letters(cipher), text, to_letters(encrypted)
    )


@dataclass(frozen=True)
class VigenereRows:
    """A message, the key written repeatedly under it and the result."""

    plaintext: str
    keystream: str
    ciphertext: str
    # positions[i] = i mod L, the key position that shifts letter i.
    positions: tuple[int, ...]


def vigenere_rows(text: str, key: str) -> VigenereRows:
    """Encrypts `text` under the repeating `key` and lines the rows up."""
    length = len(key)
    positions = tuple(i % length for i in range(len(text)))
    # k_{i mod L} for every position i.
    keystream = "".join(key[p] for p in positions)
    ciphertext = vigenere.encrypt(to_symbols(text), to_symbols(key), LETTERS)
    return VigenereRows(text, keystream, to_letters(ciphertext), positions)


@dataclass(frozen=True)
class Column:
    """The letters one key position shifts: a Caesar cipher of its own."""

    position: int
    key_letter: str
    indices: tuple[int, ...]
    plain: str
    cipher: str


def vigenere_columns(rows: VigenereRows, key_length: int) -> tuple[Column, ...]:
    """Splits `rows` into its `key_length` columns, i = p, p + L, p + 2L, ..."""
    columns = []
    for p in range(key_length):
        indices = tuple(range(p, len(rows.plaintext), key_length))
        columns.append(
            Column(
                position=p,
                key_letter=rows.keystream[p],
                indices=indices,
                plain="".join(rows.plaintext[i] for i in indices),
                cipher="".join(rows.ciphertext[i] for i in indices),
            )
        )
    return tuple(columns)
