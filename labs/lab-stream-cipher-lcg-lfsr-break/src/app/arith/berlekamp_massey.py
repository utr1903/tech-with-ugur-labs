"""Lecture step: the shortest register that produces a bit string.

Berlekamp-Massey reads sigma_0, sigma_1, ... one bit at a time and keeps
the shortest register (length Lambda, connection polynomial
T(X) = 1 + tau_1 X + ... + tau_Lambda X^Lambda) that reproduces every bit
so far, where the recurrence is
sigma_{i+L} = XOR_{j=1..L} tau_j * sigma_{i+L-j}.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.errors import CipherError


@dataclass(frozen=True)
class Register:
    """A linear feedback shift register in the lab's notation."""

    length: int  # Lambda
    polynomial: int  # T(X), bit j = tau_j, bit 0 = 1; equals 1 when length == 0


def _run(bits: Sequence[int]) -> tuple[Register, tuple[int, ...]]:
    """Runs Berlekamp-Massey, returning the final register and Lambda after each bit."""
    if any(bit not in (0, 1) for bit in bits):
        raise CipherError("a bit must be 0 or 1")
    poly = 1  # T(X), current connection polynomial
    prev = 1  # T(X) as it was before the last length change
    length = 0
    gap = 1  # how far prev must be shifted: X^gap
    history = 0  # bit k holds sigma_{n-k} once sigma_n is shifted in
    lengths: list[int] = []
    for n, bit in enumerate(bits):
        history = (history << 1) | bit
        # Discrepancy d = sigma_n XOR XOR_j tau_j sigma_{n-j}; with
        # tau_0 = 1 this is the parity of one AND of T and the history.
        d = (poly & history).bit_count() & 1
        if d == 0:
            gap += 1
        elif 2 * length <= n:
            # The register must grow: Lambda' = n + 1 - Lambda, and the
            # old polynomial becomes the correction term.
            old = poly
            poly ^= prev << gap
            length = n + 1 - length
            prev = old
            gap = 1
        else:
            # Same length suffices: cancel the discrepancy with X^gap * prev.
            poly ^= prev << gap
            gap += 1
        lengths.append(length)
    return Register(length, poly), tuple(lengths)


def berlekamp_massey(bits: Sequence[int]) -> Register:
    """Returns the shortest register that produces `bits`."""
    return _run(bits)[0]


def complexity_profile(bits: Sequence[int]) -> tuple[int, ...]:
    """Returns Lambda after 1, 2, ..., len(bits) bits."""
    return _run(bits)[1]
