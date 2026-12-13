"""Step 2 of the lecture: perfect secrecy, checked by counting every case.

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
# the top bit instead would show almost nothing: the text is almost
# entirely ASCII, so a message's top bit is nearly always 0 anyway.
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


def _validate(prior: Sequence[Fraction], keys: Sequence[int]) -> None:
    """Refuses a prior or key space the counting is not defined for."""
    if len(prior) != SYMBOLS:
        raise AttackError("the prior needs exactly 256 entries")
    if not keys or any(not 0 <= k < SYMBOLS for k in keys):
        raise AttackError("the keys must be a non-empty list of values 0 to 255")


def _cipher_probability(
    prior: Sequence[Fraction], allowed: frozenset[int], c: int
) -> Fraction:
    """Computes Pr[C = c] for a key drawn uniformly from `allowed`."""
    # Pr[C = c] = sum over m of Pr[M = m] * Pr[K = m XOR c], where
    # Pr[K = k] = 1 / |K| on the allowed keys.
    total = sum((prior[m] for m in range(SYMBOLS) if m ^ c in allowed), Fraction(0))
    return total / len(allowed)


def _joint(
    prior: Sequence[Fraction], allowed: frozenset[int], m: int, c: int
) -> Fraction:
    """Computes Pr[M = m, C = c] = Pr[M = m] * Pr[K = m XOR c]."""
    return prior[m] / len(allowed) if m ^ c in allowed else Fraction(0)


def cipher_probability(
    prior: Sequence[Fraction], keys: Sequence[int], c: int
) -> Fraction:
    """Returns Pr[C = c] when the key is uniform on `keys`."""
    _validate(prior, keys)
    return _cipher_probability(prior, frozenset(keys), c)


def posterior(
    prior: Sequence[Fraction], keys: Sequence[int], m: int, c: int
) -> Fraction:
    """Returns Pr[M = m | C = c], refusing a ciphertext that cannot occur."""
    _validate(prior, keys)
    allowed = frozenset(keys)
    p_cipher = _cipher_probability(prior, allowed, c)
    # Bayes needs a division by Pr[C = c], so it must be above zero.
    if p_cipher == 0:
        raise AttackError(f"the ciphertext {c} cannot occur, so it has no posterior")
    # Pr[M = m | C = c] = Pr[M = m, C = c] / Pr[C = c]
    return _joint(prior, allowed, m, c) / p_cipher


def check_perfect_secrecy(
    prior: Sequence[Fraction], keys: Sequence[int]
) -> SecrecyResult:
    """Counts the pairs (m, c) where seeing c leaves the prior of m unchanged."""
    _validate(prior, keys)
    allowed = frozenset(keys)
    # Pr[C = c] once per c, not once per pair.
    p_cipher = [_cipher_probability(prior, allowed, c) for c in range(SYMBOLS)]
    pairs = equal = 0
    witness: tuple[int, int] | None = None
    for m in range(SYMBOLS):
        for c in range(SYMBOLS):
            # A ciphertext that cannot occur has no posterior to compare.
            if p_cipher[c] == 0:
                continue
            pairs += 1
            # Pr[M = m | C = c] = Pr[M = m, C = c] / Pr[C = c]
            if _joint(prior, allowed, m, c) / p_cipher[c] == prior[m]:
                equal += 1
            elif witness is None:
                witness = (m, c)
    return SecrecyResult(pairs, equal, witness)


def ruled_out(
    prior: Sequence[Fraction], keys: Sequence[int], c: int
) -> tuple[int, ...]:
    """Lists the messages that could have been sent but that `c` rules out."""
    _validate(prior, keys)
    allowed = frozenset(keys)
    # Pr[M = m] > 0 but Pr[M = m, C = c] = 0: the key space cannot map m to c.
    return tuple(
        m for m in range(SYMBOLS) if prior[m] > 0 and _joint(prior, allowed, m, c) == 0
    )


def boosted(prior: Sequence[Fraction], keys: Sequence[int], c: int) -> tuple[int, ...]:
    """Lists the messages whose posterior given `c` is above their prior."""
    # Pr[M = m | C = c] > Pr[M = m]: the mass of the ruled-out messages
    # moved onto the messages that remain.
    return tuple(m for m in range(SYMBOLS) if posterior(prior, keys, m, c) > prior[m])


def two_byte_consistent(ciphertext: tuple[int, int]) -> int:
    """Counts the two-byte messages one one-byte key maps to `ciphertext`."""
    c = ciphertext
    # m = (c[0] XOR k, c[1] XOR k) for the one key k used on both bytes;
    # distinct keys give distinct messages, so the set size is the count.
    return len({(c[0] ^ k, c[1] ^ k) for k in range(SYMBOLS)})
