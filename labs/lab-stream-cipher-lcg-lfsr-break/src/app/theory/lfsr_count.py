"""Lecture step: how many registers of length L have the maximal period.

For each length we step every tap set from the window 1 until it comes
back and count those that take exactly 2^L - 1 steps, then compare with
phi(2^L - 1) / L.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.arith.modular import euler_phi
from app.generators.lfsr import lfsr_period


@dataclass(frozen=True)
class TapCount:
    """The outcome of stepping every tap set of one length."""

    length: int  # L
    tap_sets: int  # 2^(L-1): tau_L = 1, the other L - 1 taps free
    maximal: int  # tap sets whose period is exactly 2^L - 1
    predicted: int  # phi(2^L - 1) / L


def count_maximal(length: int) -> TapCount:
    """Steps every tap set of `length` and counts the maximal ones."""
    maximal = 0
    for taps in range(1 << (length - 1)):
        # T(X) = 1 + tau_1 X + ... + tau_{L-1} X^(L-1) + X^L: the free
        # taps sit in bits 1..L-1, the constant and top terms are fixed.
        polynomial = (1 << length) | (taps << 1) | 1
        maximal += lfsr_period(polynomial) == (1 << length) - 1
    return TapCount(
        length, 1 << (length - 1), maximal, euler_phi((1 << length) - 1) // length
    )
