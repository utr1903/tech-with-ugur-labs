"""Checks for finding an LFSR from known keystream bits and running it back."""

from __future__ import annotations

import pytest

from app.arith.berlekamp_massey import Register, complexity_profile
from app.arith.bits import to_bits
from app.attacks.lfsr_solve import fit_register, has_top_tap, rewind_lfsr
from app.errors import AttackError
from app.generators.hashctr import HashKey, hash_bytes
from app.generators.lfsr import LfsrKey, lfsr_bits, lfsr_bytes
from app.keys.conftest import make_entropy
from app.keys.draw import draw_lfsr
from app.net.format import HEADER
from app.tuning import BM_MARGIN_BITS, LFSR_LENGTHS

# Byte offsets of a first message: the start, one in, and a rerun's.
_OFFSETS = (0, 1, 777)
_HEADER_BITS = 8 * len(HEADER)


def _header_bits(key: LfsrKey, offset: int) -> tuple[int, ...]:
    """Returns the keystream bits under a header that starts at byte `offset`."""
    return to_bits(lfsr_bytes(key, offset, len(HEADER)))


@pytest.mark.parametrize("length", LFSR_LENGTHS)
def test_the_header_gives_the_whole_key_at_every_offset(length: int) -> None:
    # Property: length and taps are accepted from the header and the key
    # rewound to the first bit is the true key, whatever the offset.
    key = draw_lfsr(length, make_entropy(f"fit{length}"))
    for offset in _OFFSETS:
        bits = _header_bits(key, offset)
        fit = fit_register(bits)
        assert fit.accepted and fit.known_bits == _HEADER_BITS
        assert fit.register == Register(length, key.polynomial)
        assert rewind_lfsr(fit.register, bits, 8 * offset) == key


@pytest.mark.parametrize("length", LFSR_LENGTHS)
def test_the_profile_stops_rising_at_two_l(length: int) -> None:
    # Property: Lambda is L after 2L bits and stays L to the end.
    key = draw_lfsr(length, make_entropy(f"profile{length}"))
    profile = complexity_profile(_header_bits(key, 0))
    assert profile[2 * length - 1 :] == (length,) * (_HEADER_BITS - 2 * length + 1)


def test_hash_counter_bits_and_zero_bits_are_not_accepted() -> None:
    # Property: a random-looking keystream needs about n/2 register cells
    # and all-zero bits need none, so neither is accepted.
    control = to_bits(hash_bytes(HashKey(bytes(range(32))), 0, len(HEADER)))
    fit = fit_register(control)
    assert not fit.accepted and fit.register.length > _HEADER_BITS // 2 - 16
    zeros = fit_register((0,) * _HEADER_BITS)
    assert not zeros.accepted and zeros.register.length == 0


def test_too_few_bits_are_not_accepted() -> None:
    # Property: with fewer than 2L + margin bits the register is found
    # but refused; one bit more than the threshold accepts it.
    key = draw_lfsr(61, make_entropy("short"))
    needed = 2 * 61 + BM_MARGIN_BITS
    bits = lfsr_bits(key, 5, needed)
    assert fit_register(bits).accepted
    short = fit_register(bits[:-1])
    assert not short.accepted and short.register.length == 61
    assert short.known_bits == needed - 1


def test_a_register_without_a_top_tap_cannot_be_rewound() -> None:
    # Property: tau_L = 0 means the step cannot be undone, so the fit is
    # refused and rewinding it says so in one line.
    # sigma_{i+3} = sigma_{i+1} has T = 1 + X^2 + (no X^3 term); shortest length 3.
    bits = (1, 1, 0) + (1, 0) * 300
    fit = fit_register(bits)
    assert fit.register.polynomial >> fit.register.length & 1 == 0
    assert not fit.accepted
    with pytest.raises(AttackError, match="top tap"):
        rewind_lfsr(fit.register, bits, 0)


def test_too_few_bits_to_fill_the_window_are_refused() -> None:
    # Property: a register of length L needs L bits to read its window from.
    with pytest.raises(AttackError, match="bits"):
        rewind_lfsr(Register(8, (1 << 8) | 1), (1, 0, 1), 0)


def test_a_negative_bit_offset_is_refused() -> None:
    # Property: stepping back a negative number of times has no meaning,
    # so it is a plain error instead of a silent no-op.
    register = Register(8, (1 << 8) | 1)
    with pytest.raises(AttackError, match="bit offset"):
        rewind_lfsr(register, (1,) * 8, -1)


def test_the_top_tap_rule_is_one_helper() -> None:
    # Property: length 0 and tau_L = 0 have no top tap; tau_L = 1 has one.
    assert not has_top_tap(Register(0, 1))
    assert not has_top_tap(Register(3, 0b0101))
    assert has_top_tap(Register(3, 0b1011))
