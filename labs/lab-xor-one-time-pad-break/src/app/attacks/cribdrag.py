"""Step 3 of the lecture, crib-dragging: slide a guessed phrase along c_1 XOR c_2.

Two messages under one pad give c_1 XOR c_2 = m_1 XOR m_2, the pad
cancelled. If a phrase w really sits in one message at offset i, then
XOR-ing it into that spot reveals the other message's bytes there.
Eve tries every offset and keeps the ones whose revealed bytes read
most like English.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from app.errors import AttackError
from app.stats.ngrams import NgramModel, fitness
from app.xor.core import xor_bytes

# Printable ASCII, space to tilde: the only bytes prose is made of.
_PRINTABLE = range(0x20, 0x7F)


@dataclass(frozen=True)
class Placement:
    """One guess: the phrase at an offset, the bytes it reveals, its score."""

    crib: bytes
    offset: int
    revealed: bytes
    score: float


def _check(crib: bytes, common: int, order: int) -> None:
    """Refuses a crib that is empty, too short to score, non-ASCII or too long."""
    # Each refusal names the numbers, so the reader can fix the phrase.
    if not crib:
        raise AttackError("the crib is empty, give a phrase to slide along")
    if not crib.isascii():
        raise AttackError("the crib must be plain ASCII text")
    if len(crib) < order:
        raise AttackError(
            f"the crib has {len(crib)} bytes, at least {order} are needed to score it"
        )
    # No partner byte exists past the shorter message.
    if len(crib) > common:
        raise AttackError(
            f"the crib has {len(crib)} bytes but the messages share only {common}"
        )


def _score(revealed: bytes, model: NgramModel) -> float:
    """Scores revealed bytes per byte, or minus infinity if any is not text."""
    # Prose holds only printable ASCII: one other byte rules the offset out.
    if any(b not in _PRINTABLE for b in revealed):
        return -math.inf
    # score = F(revealed) / len(revealed): per byte, so cribs compare
    return fitness(revealed, model) / len(revealed)


def drag(
    first: bytes, second: bytes, crib: bytes, model: NgramModel
) -> tuple[Placement, ...]:
    """Places `crib` at every offset of c_1 XOR c_2, best first, ties by offset."""
    common = min(len(first), len(second))
    _check(crib, common, model.order)
    # The pad cancels: x = c_1 XOR c_2 = m_1 XOR m_2, over the common length.
    x = xor_bytes(first[:common], second[:common])
    placements = []
    for i in range(common - len(crib) + 1):
        # m_2[i, i+l) = (c_1 XOR c_2)[i, i+l) XOR w
        revealed = xor_bytes(x[i : i + len(crib)], crib)
        placements.append(Placement(crib, i, revealed, _score(revealed, model)))
    # Highest score first; the offset breaks ties so the order is fixed.
    return tuple(sorted(placements, key=lambda p: (-p.score, p.offset)))


def best_placements(
    first: bytes, second: bytes, cribs: Sequence[bytes], model: NgramModel
) -> tuple[Placement, ...]:
    """Returns each crib's best placement, the most English-looking first."""
    # One drag per phrase; only its winner is kept.
    winners = [drag(first, second, crib, model)[0] for crib in cribs]
    # sorted is stable, so equal scores keep the list's own order.
    return tuple(sorted(winners, key=lambda p: -p.score))
