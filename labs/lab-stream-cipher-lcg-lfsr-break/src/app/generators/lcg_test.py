"""Checks for the linear congruential generator."""

from __future__ import annotations

import pytest

from app.errors import CipherError
from app.generators.lcg import (
    LcgKey,
    hull_dobell,
    lcg_bytes,
    lcg_next,
    lcg_period,
    lcg_previous,
    lcg_words,
)

PARK_MILLER = LcgKey(16807, 0, 2**31 - 1, 1)


def test_park_miller_gives_the_published_ten_thousandth_value() -> None:
    # Property: word 9999 is rho_10000, which Park and Miller published
    # as 1043618065 for seed 1.
    assert lcg_words(PARK_MILLER, 9999, 1) == (1043618065,)


def test_words_start_after_the_start_state() -> None:
    # Property: word 0 is rho_1 = (alpha * rho_0 + beta) mod mu; rho_0
    # itself is never output.
    key = LcgKey(5, 3, 16, 7)
    assert lcg_words(key, 0, 3) == (6, 1, 8)
    assert lcg_next(key, 7) == 6


def test_the_worked_example_of_the_maths_notes() -> None:
    # Property: for alpha = 5, beta = 3, mu = 16, rho_0 = 7 the closed form
    # 5^3 * 7 + 3 * (1 + 5 + 25) = 968 = 8 (mod 16) is rho_3; the words are
    # 00 00 00 06 00 00 00 01 ...; under "From: al" they give the
    # ciphertext 46 72 6f 6b 3a 20 61 6d; one step back from 6 is 7.
    key = LcgKey(5, 3, 16, 7)
    assert lcg_words(key, 0, 4) == (6, 1, 8, 11)
    assert (5**3 * 7 + 3 * (1 + 5 + 25)) % 16 == lcg_words(key, 2, 1)[0] == 8
    z = lcg_bytes(key, 0, 8)
    assert z.hex() == "0000000600000001"
    assert bytes(m ^ k for m, k in zip(b"From: al", z, strict=True)).hex() == (
        "46726f6b3a20616d"
    )
    assert lcg_previous(key, 6) == 7
    assert hull_dobell(5, 3, 16) and lcg_period(key) == 16


def test_word_bytes_are_big_endian() -> None:
    # Property: rho_1 = 0x010204 is written 00 01 02 04, most significant first.
    key = LcgKey(1, 1, 2**32, 0x010203)
    assert lcg_bytes(key, 0, 4) == bytes([0, 1, 2, 4])


def test_any_slice_equals_the_slice_of_the_whole_stream() -> None:
    # Property: bytes o .. o+n-1 do not depend on how the stream is cut,
    # also when o and n are not multiples of the word size.
    key = LcgKey(1664525, 1013904223, 2**32, 12345)
    whole = lcg_bytes(key, 0, 200)
    for offset in (0, 1, 2, 3, 4, 5, 17, 99):
        for length in (0, 1, 3, 4, 7, 50):
            assert lcg_bytes(key, offset, length) == whole[offset : offset + length]


def test_unaligned_slices_hold_below_a_full_word_modulus() -> None:
    # Property: with mu = 2^31 - 1 (Park-Miller) every word has a zero
    # top byte, and slices not aligned to words still match the whole.
    whole = lcg_bytes(PARK_MILLER, 0, 200)
    for offset in (0, 1, 2, 3, 5, 31, 98):
        for length in (1, 3, 4, 9, 40):
            part = lcg_bytes(PARK_MILLER, offset, length)
            assert part == whole[offset : offset + length]


def test_a_word_with_a_non_zero_top_byte_is_written_most_significant_first() -> None:
    # Property: rho_1 = 0x01020304 is written 01 02 03 04, and a slice
    # that starts inside the word returns the tail of those bytes.
    key = LcgKey(1, 1, 2**32, 0x01020303)
    assert lcg_bytes(key, 0, 4) == bytes([1, 2, 3, 4])
    assert lcg_bytes(key, 1, 3) == bytes([2, 3, 4])


def test_previous_undoes_next() -> None:
    # Property: rho_i = alpha^-1 (rho_{i+1} - beta) mod mu for a unit alpha.
    key = LcgKey(1664525, 1013904223, 2**32, 99)
    state = key.start
    for _ in range(100):
        following = lcg_next(key, state)
        assert lcg_previous(key, following) == state
        state = following


def test_previous_needs_a_multiplier_coprime_to_the_modulus() -> None:
    # Property: an even multiplier modulo 2^32 has no inverse, so the
    # step cannot be run backwards.
    with pytest.raises(CipherError):
        lcg_previous(LcgKey(2, 1, 2**32, 0), 5)


def test_hull_dobell_on_published_generators() -> None:
    # Property: the two textbook full-period generators pass, and the
    # Park-Miller one (beta = 0) and a multiplier of 3 mod 4 fail.
    assert hull_dobell(1664525, 1013904223, 2**32)
    assert hull_dobell(1103515245, 12345, 2**31)
    assert not hull_dobell(16807, 0, 2**31 - 1)
    assert not hull_dobell(65539, 0, 2**31)


def test_hull_dobell_refuses_a_modulus_below_one() -> None:
    # Property: the theorem has no meaning for mu < 1, so it is refused.
    for modulus in (0, -5):
        with pytest.raises(CipherError):
            hull_dobell(1, 1, modulus)


def test_hull_dobell_is_exactly_full_period_modulo_sixteen() -> None:
    # Property: for every (alpha, beta) the theorem holds exactly when
    # the period is 16 from every start.
    for alpha in range(16):
        for beta in range(16):
            full = all(lcg_period(LcgKey(alpha, beta, 16, s)) == 16 for s in range(16))
            assert hull_dobell(alpha, beta, 16) == full


def test_period_counts_the_cycle_that_is_reached() -> None:
    # Property: x -> x + 3 modulo 12 cycles through 4 values.
    assert lcg_period(LcgKey(1, 3, 12, 0)) == 4


@pytest.mark.parametrize(
    "args",
    [
        (1, 0, 1, 0),  # modulus below 2
        (1, 0, 2**32 + 1, 0),  # modulus above four bytes
        (1, 0, 10, 10),  # start not below the modulus
        (1, 0, 10, -1),
        (10, 0, 10, 1),  # multiplier not below the modulus
        (1, 10, 10, 1),  # increment not below the modulus
        (-1, 0, 10, 1),
    ],
)
def test_a_key_outside_its_ranges_is_refused(args: tuple[int, int, int, int]) -> None:
    # Property: every field is range-checked when the key is built.
    with pytest.raises(CipherError):
        LcgKey(*args)


def test_a_slice_deep_in_a_long_stream_equals_the_slice_of_the_whole() -> None:
    # Property: bytes 30000..30019 of a 30720-byte stream are the same
    # whether the stream is produced whole or from that offset.
    key = LcgKey(1664525, 1013904223, 2**32, 1)
    whole = lcg_bytes(key, 0, 30720)
    assert lcg_bytes(key, 30001, 19) == whole[30001:30020]
