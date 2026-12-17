"""The hand examples the figures draw, computed by the lab's own generators.

The numbers are the post's and the README's worked examples, small
enough to check by hand: an LCG with alpha = 5, beta = 3, mu = 16,
rho_0 = 7 and an LFSR of length 4 with T(X) = 1 + X^3 + X^4 started at
1 0 1 1. Every bit a figure shows comes from the functions here, which
take them from the generators and from XOR, never from typed values.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.generators.lcg import WORD_BYTES, LcgKey, lcg_words
from app.generators.lfsr import LfsrKey, lfsr_bits
from app.net.format import HEADER
from app.xor.core import xor_bytes

LCG_EXAMPLE = LcgKey(multiplier=5, increment=3, modulus=16, start=7)
# L = 4, T(X) = 1 + X^3 + X^4 (bit j = tau_j), sigma_0..sigma_3 = 1 0 1 1.
LFSR_EXAMPLE = LfsrKey(length=4, polynomial=0b11001, state=0b1011)
# The first bytes of the public header every message starts with:
# "From: al" under the LCG's two words, "Fr" under the LFSR's two bytes.
LCG_PLAINTEXT = HEADER[:8]
LFSR_PLAINTEXT = HEADER[:2]


@dataclass(frozen=True)
class LfsrFrame:
    """The register at one step: cells[r] is sigma_{step+r}."""

    step: int
    cells: tuple[int, ...]
    taps: tuple[int, ...]  # cell indexes r = L - j with tau_j = 1, ascending
    output_bit: int  # sigma_step, the bit that leaves
    feedback_bit: int  # sigma_{step+L}, the bit that enters


@dataclass(frozen=True)
class XorRows:
    """A message, the keystream under it and the ciphertext, byte for byte."""

    plaintext: bytes
    keystream: bytes
    ciphertext: bytes


@dataclass(frozen=True)
class LcgStep:
    """One LCG step: rho_index -> alpha * rho_index + beta -> rho_{index+1}."""

    index: int
    before: int
    product_sum: int  # alpha * before + beta, before the reduction mod mu
    after: int
    word: bytes  # rho_{index+1} as keystream bytes, most significant first


def _tap_cells(key: LfsrKey) -> tuple[int, ...]:
    """Returns the cells the feedback reads: tau_j taps sigma_{i+L-j}."""
    taps = (j for j in range(1, key.length + 1) if key.polynomial >> j & 1)
    return tuple(sorted(key.length - j for j in taps))


def lfsr_frames(key: LfsrKey, count: int) -> tuple[LfsrFrame, ...]:
    """Returns the register at steps 0 .. count-1."""
    taps = _tap_cells(key)
    # Bits 0 .. count+L-1 cover every frame's cells and its new bit.
    bits = lfsr_bits(key, 0, count + key.length)
    return tuple(
        LfsrFrame(
            step=i,
            cells=bits[i : i + key.length],
            taps=taps,
            output_bit=bits[i],
            feedback_bit=bits[i + key.length],
        )
        for i in range(count)
    )


def xor_rows(plaintext: bytes, keystream: bytes) -> XorRows:
    """Returns the three rows of c = m XOR z."""
    return XorRows(plaintext, keystream, xor_bytes(plaintext, keystream))


def lcg_steps(key: LcgKey, count: int) -> tuple[LcgStep, ...]:
    """Returns the first `count` steps from rho_0."""
    states = (key.start, *lcg_words(key, 0, count))
    return tuple(
        LcgStep(
            index=i,
            before=states[i],
            product_sum=key.multiplier * states[i] + key.increment,
            after=states[i + 1],
            word=states[i + 1].to_bytes(WORD_BYTES, "big"),
        )
        for i in range(count)
    )
