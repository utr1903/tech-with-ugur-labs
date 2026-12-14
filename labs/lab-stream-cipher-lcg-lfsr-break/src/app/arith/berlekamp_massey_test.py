"""Checks for Berlekamp-Massey against an independent exhaustive search."""

from __future__ import annotations

import random
from itertools import product

import pytest

from app.arith.berlekamp_massey import (
    Register,
    berlekamp_massey,
    complexity_profile,
)
from app.errors import CipherError


def _produces(taps: tuple[int, ...], bits: tuple[int, ...]) -> bool:
    """Says whether the register with taps (tau_1..tau_L) generates `bits`."""
    length = len(taps)
    # sigma_{i+L} = XOR_j tau_j * sigma_{i+L-j} for every bit from index L on.
    for i in range(length, len(bits)):
        value = 0
        for j in range(1, length + 1):
            value ^= taps[j - 1] & bits[i - j]
        if value != bits[i]:
            return False
    return True


def _shortest_registers(bits: tuple[int, ...]) -> tuple[int, set[int]]:
    """Tries every length 0, 1, 2, ... and every tap choice.

    Returns the first length at which some register produces `bits` and
    the polynomials (bit j = tau_j, bit 0 = 1) of all registers of it.
    """
    for length in range(len(bits) + 1):
        found = {
            1 | sum(tau << (j + 1) for j, tau in enumerate(taps))
            for taps in product((0, 1), repeat=length)
            if _produces(taps, bits)
        }
        if found:
            return length, found
    raise AssertionError("length len(bits) always works")


def _regenerates(register: Register, bits: tuple[int, ...]) -> bool:
    """Says whether `register` reproduces `bits` from index Lambda on."""
    taps = tuple((register.polynomial >> j) & 1 for j in range(1, register.length + 1))
    return _produces(taps, bits)


def test_all_zero_bits_need_no_register() -> None:
    # Property: zeros are produced by the empty register, T(X) = 1.
    assert berlekamp_massey((0,) * 10) == Register(0, 1)


def test_a_single_one_after_zeros_needs_the_whole_length() -> None:
    # Property: n-1 zeros then a one has complexity n; the register has
    # no bit after index n to constrain its taps, so only Lambda is pinned.
    for n in range(1, 12):
        bits = (0,) * (n - 1) + (1,)
        assert berlekamp_massey(bits).length == n


def test_the_polynomial_degree_can_be_smaller_than_the_length() -> None:
    # Property: 1,0,0,... needs Lambda = 1 but tau_1 = 0, so T(X) = 1:
    # sigma_{i+1} = 0 for every i.
    assert berlekamp_massey((1, 0, 0, 0, 0, 0, 0, 0)) == Register(1, 1)


def test_the_unique_worked_example_of_the_maths_notes() -> None:
    # Property: for the 2L = 8 bits 1,0,1,1,1,1,0,0 of a length-4 register,
    # Berlekamp-Massey's register after each bit is, in order, 1 + X, 1,
    # 1 + X^2, 1 + X + X^2, 1 + X, 1 + X, 1 + X + X^2 + X^3 + X^4 and
    # finally 1 + X^3 + X^4, the only register of length 4 that fits.
    bits = (1, 0, 1, 1, 1, 1, 0, 0)
    steps = [berlekamp_massey(bits[:n]) for n in range(1, 9)]
    assert steps == [
        Register(1, 0b11),
        Register(1, 0b1),
        Register(2, 0b101),
        Register(2, 0b111),
        Register(3, 0b11),
        Register(3, 0b11),
        Register(4, 0b11111),
        Register(4, 0b11001),
    ]
    assert complexity_profile(bits) == (1, 1, 2, 2, 3, 3, 4, 4)
    assert _shortest_registers(bits) == (4, {0b11001})


def test_the_ambiguous_example_of_the_maths_notes() -> None:
    # Property: for 0,0,1,1,0,1,1,1,0 the shortest length is 5. Two
    # registers of length 5 produce it (the string is shorter than 2*5,
    # so the register is not forced); Berlekamp-Massey returns
    # T(X) = 1 + X^3 + X^5, i.e. bits 0b101001 = 41, which stands for
    # sigma_{i+5} = sigma_{i+2} XOR sigma_i (the other register is
    # 1 + X^2 + X^4 + X^5 = 0b110101). By hand: sigma_5 = 1 XOR 0 = 1,
    # sigma_6 = 1 XOR 0 = 1, sigma_7 = 0 XOR 1 = 1, sigma_8 = 1 XOR 1 = 0.
    bits = (0, 0, 1, 1, 0, 1, 1, 1, 0)
    length, all_registers = _shortest_registers(bits)
    assert length == 5
    assert all_registers == {0b101001, 0b110101}
    assert berlekamp_massey(bits) == Register(5, 0b101001)
    # The two registers part at the tenth bit: sigma_9 = sigma_6 XOR sigma_4
    # = 1 under the first, sigma_9 = sigma_7 XOR sigma_5 XOR sigma_4 = 0
    # under the second.
    assert _produces((0, 0, 1, 0, 1), (*bits, 1))
    assert _produces((0, 1, 0, 1, 1), (*bits, 0))


def test_agrees_with_exhaustive_search_on_every_string_up_to_length_twelve() -> None:
    # Property: the length is the minimum one, and the returned
    # polynomial is one of the registers of that length.
    for n in range(1, 13):
        for bits in product((0, 1), repeat=n):
            length, registers = _shortest_registers(bits)
            result = berlekamp_massey(bits)
            assert result.length == length
            assert result.polynomial in registers


def test_agrees_with_exhaustive_search_on_random_strings_of_sixteen() -> None:
    # Property: the same check on longer strings, drawn reproducibly.
    rng = random.Random(7)
    for _ in range(200):
        bits = tuple(rng.randrange(2) for _ in range(16))
        length, registers = _shortest_registers(bits)
        result = berlekamp_massey(bits)
        assert result.length == length
        assert result.polynomial in registers


def test_the_register_regenerates_its_input() -> None:
    # Property: every bit from index Lambda on obeys the recurrence.
    rng = random.Random(8)
    for n in range(1, 60):
        bits = tuple(rng.randrange(2) for _ in range(n))
        assert _regenerates(berlekamp_massey(bits), bits)


def test_the_register_regenerates_a_long_random_input() -> None:
    # Property: for 8192 random bits the register still reproduces every
    # bit from index Lambda on, and Lambda is close to half the length.
    rng = random.Random(9)
    bits = tuple(rng.randrange(2) for _ in range(8192))
    register = berlekamp_massey(bits)
    # Keep the last Lambda bits as an int with the newest bit lowest, so
    # bit (j-1) is sigma_{i-j}; then sigma_i = XOR_j tau_j sigma_{i-j}
    # is the parity of (window AND (T >> 1)), the whole recurrence at once.
    taps = register.polynomial >> 1
    mask = (1 << register.length) - 1
    window = 0
    for bit in bits[: register.length]:
        window = ((window << 1) | bit) & mask
    for bit in bits[register.length :]:
        assert (window & taps).bit_count() & 1 == bit
        window = ((window << 1) | bit) & mask
    assert abs(register.length - 4096) < 40


def test_complexity_profile_is_non_decreasing_and_ends_at_the_length() -> None:
    # Property: Lambda never shrinks as bits are added and the last value
    # is the final register's length.
    rng = random.Random(10)
    for _ in range(50):
        bits = tuple(rng.randrange(2) for _ in range(40))
        profile = complexity_profile(bits)
        assert len(profile) == len(bits)
        assert all(a <= b for a, b in zip(profile, profile[1:], strict=False))
        assert profile[-1] == berlekamp_massey(bits).length


def test_complexity_profile_matches_the_shortest_length_of_every_prefix() -> None:
    # Property: Lambda after n bits is the brute-force shortest length of
    # the first n bits, for every string up to length 10.
    for n in range(1, 11):
        for bits in product((0, 1), repeat=n):
            expected = tuple(_shortest_registers(bits[:k])[0] for k in range(1, n + 1))
            assert complexity_profile(bits) == expected


def test_a_value_that_is_not_a_bit_is_refused() -> None:
    # Property: only 0 and 1 are bits.
    with pytest.raises(CipherError):
        berlekamp_massey((0, 1, 2))
