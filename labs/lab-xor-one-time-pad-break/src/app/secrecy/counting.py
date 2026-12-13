"""Step 1 of the lecture: perfect secrecy, checked by counting every case.

One-byte messages with the corpus's uneven byte frequencies as prior,
encrypted as c = m XOR k. All arithmetic is exact (`Fraction`), so
"equal" means equal, not "close".
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from app.errors import AttackError

# Every byte value is a possible message, ciphertext and key.
SYMBOLS = 256

# The honest key space: every one of the 256 byte values.
UNIFORM_KEYS: tuple[int, ...] = tuple(range(SYMBOLS))

# The short key space: the lowest key bit fixed to 0, 128 keys. Fixing
# the top bit would show nothing, as the message's top bit is already
# known to be 0 in ASCII text.
EVEN_KEYS: tuple[int, ...] = tuple(range(0, SYMBOLS, 2))


@dataclass(frozen=True)
class SecrecyResult:
    """What the count found: pairs checked, pairs equal, first unequal pair."""

    pairs: int
    equal: int
    witness: tuple[int, int] | None


def prior_from_counts(counts: Sequence[int]) -> tuple[Fraction, ...]:
    """Turns 256 byte counts into the exact prior Pr[M = m]."""
    # The prior needs one count per byte value and at least one byte seen.
    total = sum(counts)
    if len(counts) != SYMBOLS or total <= 0:
        raise AttackError("the prior needs 256 byte counts that are not all zero")
    # Pr[M = m] = count_m / total
    return tuple(Fraction(c, total) for c in counts)


def check_perfect_secrecy(
    prior: Sequence[Fraction], keys: Sequence[int]
) -> SecrecyResult:
    """Counts the pairs (m, c) where seeing c leaves the prior of m unchanged."""
    allowed = frozenset(keys)
    # Pr[C = c] = sum over m of Pr[M = m] * Pr[K = m XOR c], with
    # Pr[K = k] = 1 / |K| on the allowed keys; once per c, not per pair.
    p_cipher = [
        sum((prior[m] for m in range(SYMBOLS) if m ^ c in allowed), Fraction(0))
        / len(allowed)
        for c in range(SYMBOLS)
    ]
    pairs = equal = 0
    witness: tuple[int, int] | None = None
    for m in range(SYMBOLS):
        for c in range(SYMBOLS):
            # A ciphertext that cannot occur has no posterior to compare.
            if p_cipher[c] == 0:
                continue
            pairs += 1
            # Pr[M = m | C = c] = Pr[M = m] Pr[K = m XOR c] / Pr[C = c]
            joint = prior[m] / len(allowed) if m ^ c in allowed else Fraction(0)
            if joint / p_cipher[c] == prior[m]:
                equal += 1
            elif witness is None:
                witness = (m, c)
    return SecrecyResult(pairs, equal, witness)


def posterior(
    prior: Sequence[Fraction], keys: Sequence[int], m: int, c: int
) -> Fraction:
    """Returns Pr[M = m | C = c] for one pair, by the same rule as the count."""
    allowed = frozenset(keys)
    # Pr[C = c] = sum over m' of Pr[M = m'] Pr[K = m' XOR c]
    p_cipher = sum(
        (prior[x] for x in range(SYMBOLS) if x ^ c in allowed), Fraction(0)
    ) / len(allowed)
    # Pr[M = m | C = c] = Pr[M = m] Pr[K = m XOR c] / Pr[C = c]
    joint = prior[m] / len(allowed) if m ^ c in allowed else Fraction(0)
    return joint / p_cipher


def two_byte_consistent(ciphertext: tuple[int, int]) -> int:
    """Counts the two-byte messages one one-byte key maps to `ciphertext`."""
    c1, c2 = ciphertext
    # m = (c1 XOR k, c2 XOR k) for the one key k used on both bytes;
    # distinct keys give distinct messages, so the set size is the count.
    return len({(c1 ^ k, c2 ^ k) for k in range(SYMBOLS)})
