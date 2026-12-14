"""Lecture step: the linear congruential generator (LCG).

The state follows rho_{i+1} = (alpha * rho_i + beta) mod mu. The key is
(alpha, beta, mu, rho_0). Keystream word i is rho_{i+1}: the start
state rho_0 is never output. A word is written as four bytes, most
significant byte first, so keystream byte offset o lies in word o // 4.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import gcd

from app.arith.modular import inverse
from app.errors import CipherError

WORD_BYTES = 4

# 2^32, the largest modulus a four-byte word holds: the public modulus of
# step 1, and the bound every secret modulus stays below. Defined here only.
MAX_MODULUS = 2 ** (8 * WORD_BYTES)


@dataclass(frozen=True)
class LcgKey:
    """The secret of an LCG; the modulus must fit the four-byte word."""

    multiplier: int  # alpha
    increment: int  # beta
    modulus: int  # mu, 2 <= mu <= 2**32
    start: int  # rho_0, 0 <= start < mu

    def __post_init__(self) -> None:
        """Refuses a key whose numbers are not residues of the modulus."""
        if not 2 <= self.modulus <= MAX_MODULUS:
            raise CipherError(f"the modulus must be in 2..2^32, not {self.modulus}")
        # alpha and beta are only meaningful modulo mu, so keep them reduced.
        for name in ("multiplier", "increment", "start"):
            value: int = getattr(self, name)
            if not 0 <= value < self.modulus:
                raise CipherError(f"{name} {value} is not in 0..{self.modulus - 1}")


def lcg_next(key: LcgKey, state: int) -> int:
    """Returns rho_{i+1} = (alpha * rho_i + beta) mod mu."""
    return (key.multiplier * state + key.increment) % key.modulus


def lcg_previous(key: LcgKey, state: int) -> int:
    """Returns rho_i = alpha^-1 * (rho_{i+1} - beta) mod mu (alpha must be a unit)."""
    # Without gcd(alpha, mu) = 1 several states lead to the same next one.
    if gcd(key.multiplier, key.modulus) != 1:
        raise CipherError(
            f"multiplier {key.multiplier} has no inverse modulo {key.modulus}"
        )
    return (inverse(key.multiplier, key.modulus) * (state - key.increment)) % (
        key.modulus
    )


def _check_range(first: int, count: int) -> None:
    """Refuses a negative start or count."""
    if first < 0 or count < 0:
        raise CipherError(f"cannot take {count} from position {first}")


def lcg_words(key: LcgKey, first: int, count: int) -> tuple[int, ...]:
    """Returns keystream words first .. first+count-1; word i is rho_{i+1}."""
    _check_range(first, count)
    # Step from rho_0 up to rho_first, then collect the next `count` states.
    state = key.start
    for _ in range(first):
        state = lcg_next(key, state)
    words: list[int] = []
    for _ in range(count):
        state = lcg_next(key, state)
        words.append(state)
    return tuple(words)


def lcg_bytes(key: LcgKey, offset: int, length: int) -> bytes:
    """Returns keystream bytes offset .. offset+length-1."""
    _check_range(offset, length)
    if length == 0:
        return b""
    # Cover whole words, then cut the requested slice out of them.
    first_word = offset // WORD_BYTES
    last_word = (offset + length - 1) // WORD_BYTES
    words = lcg_words(key, first_word, last_word - first_word + 1)
    data = b"".join(word.to_bytes(WORD_BYTES, "big") for word in words)
    start = offset - first_word * WORD_BYTES
    return data[start : start + length]


def _distinct_primes(n: int) -> list[int]:
    """Returns the distinct primes dividing n by trial division."""
    primes: list[int] = []
    p = 2
    while p * p <= n:
        if n % p == 0:
            primes.append(p)
            while n % p == 0:
                n //= p
        p += 1
    if n > 1:
        primes.append(n)
    return primes


def hull_dobell(multiplier: int, increment: int, modulus: int) -> bool:
    """Says whether the LCG has period mu from every start (Hull-Dobell)."""
    # The theorem is about a modulus of at least 1.
    if modulus < 1:
        raise CipherError(f"the modulus must be at least 1, not {modulus}")
    # 1. gcd(beta, mu) = 1.
    if gcd(increment, modulus) != 1:
        return False
    # 2. every prime dividing mu divides alpha - 1.
    if any((multiplier - 1) % p != 0 for p in _distinct_primes(modulus)):
        return False
    # 3. if 4 divides mu, then 4 divides alpha - 1.
    return modulus % 4 != 0 or (multiplier - 1) % 4 == 0


def lcg_period(key: LcgKey) -> int:
    """Returns the length of the cycle the states from rho_0 end up in.

    Found by iteration and a table of visited states, so only for small
    moduli and tests.
    """
    seen: dict[int, int] = {}
    state = key.start
    step = 0
    # The first repeated state closes the cycle: its length is the
    # distance between the two visits.
    while state not in seen:
        seen[state] = step
        state = lcg_next(key, state)
        step += 1
    return step - seen[state]
