"""The hand examples equal the post's, letter for letter."""

from __future__ import annotations

from app.ciphers import shift
from app.ciphers.alphabet import to_letters, to_symbols
from app.figures.examples import (
    CAESAR_KEY,
    CAESAR_TEXT,
    SUBSTITUTION_SEED,
    SUBSTITUTION_TEXT,
    VIGENERE_KEY,
    VIGENERE_TEXT,
    caesar_lookup,
    substitution_lookup,
    vigenere_columns,
    vigenere_rows,
)


def test_rot13_matches_the_post() -> None:
    lookup = caesar_lookup(CAESAR_TEXT, CAESAR_KEY)
    assert lookup.plain == "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    assert lookup.cipher == "NOPQRSTUVWXYZABCDEFGHIJKLM"
    assert lookup.message == "ATTACKATDAWN"
    assert lookup.encrypted == "NGGNPXNGQNJA"


def test_substitution_is_the_readme_runs_key() -> None:
    lookup = substitution_lookup(SUBSTITUTION_TEXT, SUBSTITUTION_SEED)
    assert lookup.cipher == "XZLKWBFETNJRQAHVGMUOPDICYS"
    assert lookup.message == "HATASSOON"
    assert lookup.encrypted == "EXOXUUHHA"


def test_vigenere_matches_the_textbook_pair() -> None:
    rows = vigenere_rows(VIGENERE_TEXT, VIGENERE_KEY)
    assert rows.plaintext == "ATTACKATDAWN"
    assert rows.keystream == "LEMONLEMONLE"
    assert rows.ciphertext == "LXFOPVEFRNHR"
    assert rows.positions == tuple(i % 5 for i in range(12))


def test_columns_are_five_caesars() -> None:
    columns = vigenere_columns(vigenere_rows(VIGENERE_TEXT, VIGENERE_KEY), 5)
    assert [(c.key_letter, c.plain, c.cipher) for c in columns] == [
        ("L", "AKW", "LVH"),
        ("E", "TAN", "XER"),
        ("M", "TT", "FF"),
        ("O", "AD", "OR"),
        ("N", "CA", "PN"),
    ]
    assert [c.position for c in columns] == [0, 1, 2, 3, 4]
    assert columns[0].indices == (0, 5, 10)
    assert columns[4].indices == (4, 9)


def test_each_column_is_a_caesar_under_its_key_letter() -> None:
    columns = vigenere_columns(vigenere_rows(VIGENERE_TEXT, VIGENERE_KEY), 5)
    for column in columns:
        k = to_symbols(column.key_letter)[0]
        expected = to_letters(shift.encrypt(to_symbols(column.plain), k, 26))
        assert column.cipher == expected
