"""Lecture step: how many LCGs have the full period (Hull-Dobell, by counting).

For a small modulus we step every pair (alpha, beta) and count those whose
state returns to 0 after exactly mu steps and not before, then compare
with the Hull-Dobell conditions.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.generators.lcg import hull_dobell


@dataclass(frozen=True)
class PeriodCount:
    """The outcome of stepping every (alpha, beta) of one modulus."""

    pairs: int  # mu * mu
    full_period: int  # pairs that returned to 0 after exactly mu steps
    predicted: int  # pairs for which Hull-Dobell holds
    disagreements: int  # pairs where the two answers differ


def _has_full_period(alpha: int, beta: int, modulus: int) -> bool:
    """Says whether rho_0 = 0 returns to 0 after exactly `modulus` steps."""
    state = 0
    # rho_{i+1} = (alpha * rho_i + beta) mod mu; a return to 0 before
    # step mu means a shorter cycle, and no return within mu steps means
    # 0 is not on a cycle at all.
    for step in range(1, modulus + 1):
        state = (alpha * state + beta) % modulus
        if state == 0:
            return step == modulus
    return False


def count_full_period(modulus: int) -> PeriodCount:
    """Steps every (alpha, beta) modulo `modulus` and compares with Hull-Dobell."""
    full = 0
    predicted = 0
    disagreements = 0
    for alpha in range(modulus):
        for beta in range(modulus):
            measured = _has_full_period(alpha, beta, modulus)
            expected = hull_dobell(alpha, beta, modulus)
            full += measured
            predicted += expected
            disagreements += measured != expected
    return PeriodCount(modulus * modulus, full, predicted, disagreements)
