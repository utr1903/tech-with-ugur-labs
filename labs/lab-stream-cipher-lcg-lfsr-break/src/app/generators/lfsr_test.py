"""Checks for the linear feedback shift register."""

from __future__ import annotations

import pytest

from app.arith.berlekamp_massey import Register, berlekamp_massey
from app.errors import CipherError
from app.generators.lfsr import (
    LfsrKey,
    lfsr_bits,
    lfsr_bytes,
    lfsr_next,
    lfsr_period,
    lfsr_previous,
)

POLY_16 = (1 << 16) | (1 << 14) | (1 << 13) | (1 << 11) | 1


def _taps(polynomial: int, length: int) -> list[int]:
    """Returns tau_0 .. tau_L of the polynomial."""
    return [(polynomial >> j) & 1 for j in range(length + 1)]


def test_published_maximal_polynomials_have_full_period() -> None:
    # Property: X^4+X^3+1, X^7+X^6+1 and X^16+X^14+X^13+X^11+1 are
    # primitive, so the window returns after 2^L - 1 steps, no sooner.
    assert lfsr_period(0b11001) == 15
    assert lfsr_period((1 << 7) | (1 << 6) | 1) == 127
    assert lfsr_period(POLY_16) == 65535


def test_the_worked_example_of_the_maths_notes() -> None:
    # Property: T(X) = 1 + X^3 + X^4 with sigma_0..sigma_3 = 1, 0, 1, 1
    # gives sigma_{i+4} = sigma_{i+1} XOR sigma_i: the bits 1011 1100 0100
    # 1101, i.e. the bytes bc 4d, period 15; one step back from the window
    # 0111 (sigma_1..sigma_4) gives 1011 again: sigma_0 = sigma_4 XOR sigma_1.
    key = LfsrKey(4, 0b11001, 0b1011)
    assert lfsr_bits(key, 0, 16) == (1, 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0, 1, 1, 0, 1)
    assert lfsr_bytes(key, 0, 2) == bytes([0xBC, 0x4D])
    assert lfsr_bits(key, 15, 4) == lfsr_bits(key, 0, 4)
    assert lfsr_previous(key, 0b0111) == 0b1011


def test_a_polynomial_that_is_not_primitive_has_a_shorter_period() -> None:
    # Property: X^4+X^3+X^2+X+1 divides X^5 - 1, so its period is 5.
    assert lfsr_period(0b11111) == 5


def test_the_first_bits_are_the_state_and_the_rest_follow_the_recurrence() -> None:
    # Property: sigma_0..sigma_{L-1} are the state bits, most significant
    # first, and sigma_{i+L} = XOR_{j=1..L} tau_j sigma_{i+L-j}.
    key = LfsrKey(16, POLY_16, 0xACE1)
    bits = lfsr_bits(key, 0, 300)
    assert bits[:16] == tuple(int(c) for c in format(0xACE1, "016b"))
    tau = _taps(POLY_16, 16)
    for i in range(300 - 16):
        expected = 0
        for j in range(1, 17):
            expected ^= tau[j] & bits[i + 16 - j]
        assert bits[i + 16] == expected


def test_bits_from_an_offset_equal_the_slice_of_the_whole() -> None:
    # Property: bits first .. first+count-1 do not depend on the cut.
    key = LfsrKey(7, (1 << 7) | (1 << 6) | 1, 0x55)
    whole = lfsr_bits(key, 0, 100)
    assert lfsr_bits(key, 13, 40) == whole[13:53]


def test_previous_undoes_next() -> None:
    # Property: running the window forwards and then back is the identity.
    key = LfsrKey(16, POLY_16, 0xBEEF)
    window = key.state
    for _ in range(200):
        following = lfsr_next(key, window)
        assert lfsr_previous(key, following) == window
        window = following


def test_next_matches_a_plain_list_model_of_the_register() -> None:
    # Property: the integer window agrees with a list of bits that shifts
    # left and appends the new bit.
    key = LfsrKey(5, 0b101001, 0b10110)
    tau = _taps(key.polynomial, 5)
    window = [int(c) for c in format(key.state, "05b")]
    value = key.state
    for _ in range(40):
        new = 0
        for j in range(1, 6):
            new ^= tau[j] & window[5 - j]
        window = [*window[1:], new]
        value = lfsr_next(key, value)
        assert value == int("".join(map(str, window)), 2)


def test_bytes_pack_the_most_significant_bit_first() -> None:
    # Property: bit i lives in byte i // 8 at value 2^(7 - i mod 8).
    key = LfsrKey(16, POLY_16, 0x8001)
    bits = lfsr_bits(key, 0, 64)
    data = lfsr_bytes(key, 0, 8)
    for i, bit in enumerate(bits):
        assert (data[i // 8] >> (7 - i % 8)) & 1 == bit
    assert data[:2] == bytes([0x80, 0x01])


def test_any_byte_slice_equals_the_slice_of_the_whole_stream() -> None:
    # Property: bytes o .. o+n-1 do not depend on how the stream is cut.
    key = LfsrKey(16, POLY_16, 0x1234)
    whole = lfsr_bytes(key, 0, 120)
    for offset in (0, 1, 2, 7, 33):
        for length in (0, 1, 5, 40):
            assert lfsr_bytes(key, offset, length) == whole[offset : offset + length]


def test_berlekamp_massey_recovers_the_register_from_two_lengths_of_bits() -> None:
    # Property: 2L output bits of a primitive register give back its
    # length and polynomial, from any non-zero start state.
    for state in (1, 0xACE1, 0xFFFF):
        key = LfsrKey(16, POLY_16, state)
        assert berlekamp_massey(lfsr_bits(key, 0, 32)) == Register(16, POLY_16)


def test_the_zero_state_outputs_zeros() -> None:
    # Property: the all-zero window is a fixed point.
    key = LfsrKey(8, 0b100011101, 0)
    assert lfsr_bytes(key, 0, 4) == bytes(4)


def test_a_slice_deep_in_a_long_stream_equals_the_slice_of_the_whole() -> None:
    # Property: bytes 30000..30019 of a 127-bit register's 30720-byte
    # stream are the same whether produced whole or from that offset.
    key = LfsrKey(127, (1 << 127) | (1 << 63) | 1, 1 << 100)
    whole = lfsr_bytes(key, 0, 30720)
    assert lfsr_bytes(key, 30000, 20) == whole[30000:30020]


@pytest.mark.parametrize(
    "args",
    [
        (0, 1, 0),  # no length
        (4, 0b11000, 1),  # tau_0 missing
        (4, 0b01001, 1),  # tau_L missing
        (4, 0b110001, 1),  # a bit above L
        (4, 0b11001, 16),  # state too wide
        (4, 0b11001, -1),
    ],
)
def test_a_key_outside_its_ranges_is_refused(args: tuple[int, int, int]) -> None:
    # Property: length, polynomial shape and state are checked on construction.
    with pytest.raises(CipherError):
        LfsrKey(*args)
