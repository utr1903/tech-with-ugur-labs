"""Checks for the table of recovery against the number of known bytes."""

from __future__ import annotations

import pytest

from app.errors import ReportError
from app.generators.hashctr import HashKey
from app.keys.draw import draw_lcg_public, draw_lcg_secret, draw_lfsr
from app.keys.testing_entropy import make_entropy
from app.keystream.generator import keystream
from app.report.known_bytes import COLUMN_NAMES, recovered_from, recovery_table
from app.tuning import LFSR_LENGTHS

COUNTS = (8, 20, 64)
TRIALS = 2


def test_the_table_has_one_row_per_byte_count_and_one_cell_per_column() -> None:
    # Property: shape is (byte counts) x (six columns), counts within 0..trials.
    rows = recovery_table(COUNTS, TRIALS, make_entropy("shape"))
    assert [r.known_bytes for r in rows] == list(COUNTS)
    assert len(COLUMN_NAMES) == 2 + len(LFSR_LENGTHS)
    for row in rows:
        assert len(row.recovered) == len(COLUMN_NAMES)
        assert all(0 <= n <= row.trials == TRIALS for n in row.recovered)


def test_the_same_entropy_gives_the_same_table() -> None:
    # Property: the table depends on the entropy source and nothing else.
    first = recovery_table(COUNTS, TRIALS, make_entropy("same"))
    assert first == recovery_table(COUNTS, TRIALS, make_entropy("same"))


def test_nothing_is_recovered_from_two_words_and_everything_from_a_header() -> None:
    # Property: 8 bytes are below every rule's minimum; 64 bytes are the header.
    rows = recovery_table((8, 64), TRIALS, make_entropy("ends"))
    assert rows[0].recovered == (0,) * len(COLUMN_NAMES)
    assert rows[1].recovered == (TRIALS,) * len(COLUMN_NAMES)


def test_an_lfsr_key_is_recovered_from_a_length_on_and_never_lost_again() -> None:
    # Property: for fixed keys the LFSR column is 0 below 2L + 64 bits, then 1.
    key = draw_lfsr(61, make_entropy("monotone"))
    stream = keystream(key, 0, 128)
    results = [recovered_from(stream, k, rule="lfsr") for k in range(8, 65, 8)]
    needed_bytes = (2 * 61 + 64 + 7) // 8
    assert results == [k >= needed_bytes for k in range(8, 65, 8)]


def test_a_secret_modulus_key_is_refused_below_five_words() -> None:
    # Property: with 16 bytes the gcd rule has too few words and nothing is claimed.
    key = draw_lcg_secret(make_entropy("refused"))
    stream = keystream(key, 0, 128)
    assert not recovered_from(stream, 16, rule="secret")
    assert recovered_from(stream, 64, rule="secret")


def test_the_hash_counter_keystream_is_not_recovered() -> None:
    # Property: no solver of the table reproduces a hash-counter keystream.
    key = HashKey(bytes(range(32)))
    stream = keystream(key, 0, 128)
    for rule in ("public", "secret", "lfsr"):
        assert not recovered_from(stream, 64, rule=rule)


def test_the_public_modulus_rule_works_from_three_words_and_not_from_two() -> None:
    # Property: 12 and 16 bytes recover a public-modulus key, 8 bytes do not.
    key = draw_lcg_public(make_entropy("public"))
    stream = keystream(key, 0, 128)
    assert [recovered_from(stream, k, rule="public") for k in (8, 12, 16)] == [
        False,
        True,
        True,
    ]


def test_the_secret_modulus_rule_starts_at_five_words() -> None:
    # Property: 16 bytes (4 words) are refused, 20 bytes (5 words) recover it.
    key = draw_lcg_secret(make_entropy("secret-start"))
    stream = keystream(key, 0, 128)
    assert not recovered_from(stream, 16, rule="secret")
    assert recovered_from(stream, 20, rule="secret")


def test_the_lfsr_rule_alone_never_returns_an_lcg() -> None:
    # Property: the LFSR column runs Berlekamp-Massey only, so a whole
    # header of LCG keystream (a register far too long to accept) gives
    # nothing, where the secret-modulus rule recovers the same bytes.
    key = draw_lcg_secret(make_entropy("lfsr-alone"))
    stream = keystream(key, 0, 128)
    assert not recovered_from(stream, 64, rule="lfsr")
    assert recovered_from(stream, 64, rule="secret")


def test_a_table_of_no_byte_counts_is_refused() -> None:
    # Property: nothing to tabulate is an error with a reader line.
    with pytest.raises(ReportError, match="at least one"):
        recovery_table((), 1, make_entropy("none"))
