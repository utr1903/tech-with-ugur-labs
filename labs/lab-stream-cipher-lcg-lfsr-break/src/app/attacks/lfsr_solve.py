"""Step 3 of the lecture: the LFSR rebuilt from known keystream bits.

Berlekamp-Massey turns the bits under the known header into the shortest
register that produces them: its length L and taps tau_j, without being
told L. The last L of the first 2L bits are a window of the state, and
because tau_L = 1 the register can be run backwards to the key's start.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.arith.berlekamp_massey import Register, berlekamp_massey
from app.errors import AttackError
from app.generators.lfsr import LfsrKey, lfsr_previous
from app.tuning import BM_MARGIN_BITS


@dataclass(frozen=True)
class LfsrFit:
    """The shortest register for some known bits, and whether Eve trusts it."""

    register: Register
    known_bits: int
    accepted: bool  # length >= 1, 2 * length + BM_MARGIN_BITS <= known_bits, tau_L = 1


def has_top_tap(register: Register) -> bool:
    """Says whether the register has length >= 1 and tau_L = 1 (bit L of T(X))."""
    # Running backwards needs tau_L = 1; a register of length 0 has no tap.
    return register.length >= 1 and (register.polynomial >> register.length) & 1 == 1


def fit_register(bits: Sequence[int]) -> LfsrFit:
    """Finds the shortest register for `bits` and decides whether to accept it."""
    register = berlekamp_massey(bits)
    length = register.length
    # A register of length L is pinned down by 2L bits; the margin asks
    # for 64 more bits that it also reproduced, which a register fitted
    # to noise (about half as long as the bits) never has.
    enough = length >= 1 and 2 * length + BM_MARGIN_BITS <= len(bits)
    return LfsrFit(register, len(bits), enough and has_top_tap(register))


def rewind_lfsr(register: Register, bits: Sequence[int], bit_offset: int) -> LfsrKey:
    """Returns the key whose keystream holds `bits` from bit `bit_offset` on."""
    length = register.length
    if not has_top_tap(register):
        raise AttackError("a register without a top tap cannot be run backwards")
    if bit_offset < 0:
        raise AttackError(f"the bit offset must be 0 or more, not {bit_offset}")
    if len(bits) < length:
        raise AttackError(
            f"{len(bits)} bits are fewer than the {length} the register needs"
        )
    # W = sigma_i * 2^(L-1) + ... + sigma_{i+L-1}, the window at the first
    # known bit i = bit_offset.
    window = 0
    for bit in bits[:length]:
        window = (window << 1) | bit
    # Each step back gives W_{i-1} from W_i; after bit_offset steps the
    # window is sigma_0 .. sigma_{L-1}, the key's state.
    probe = LfsrKey(length, register.polynomial, 0)
    for _ in range(bit_offset):
        window = lfsr_previous(probe, window)
    return LfsrKey(length, register.polynomial, window)
