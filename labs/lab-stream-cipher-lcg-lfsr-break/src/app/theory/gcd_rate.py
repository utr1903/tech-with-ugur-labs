"""Lecture step: how often a gcd of difference terms gives the secret modulus.

With Delta_i = rho_{i+2} - rho_{i+1} the terms Delta_i * Delta_{i+2} -
Delta_{i+1}^2 are all multiples of mu. The gcd of h of them is g * mu
times a leftover cofactor; heuristically the cofactor is 1 with
probability 1/zeta(h), and here that rate is measured.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass
from math import gcd

from app.errors import CipherError
from app.generators.lcg import MAX_MODULUS, LcgKey, lcg_words
from app.tuning import SECRET_MODULUS_MIN

# zeta(s) = sum k^-s is added up to this k, and the rest is estimated.
ZETA_TERMS = 1000


@dataclass(frozen=True)
class GcdRate:
    """How often the gcd of `terms` terms equals g * mu."""

    terms: int  # h
    trials: int
    exact: int  # trials whose gcd is exactly g * mu, g = gcd(Delta_0, mu)
    predicted: float  # 1 / zeta(h)


def zeta(s: int) -> float:
    """Returns zeta(s) for an integer s >= 2: a partial sum plus a tail estimate."""
    if s < 2:
        raise CipherError(f"the sum for zeta needs s of at least 2, not {s}")
    n = float(ZETA_TERMS)
    head = sum(1 / float(k) ** s for k in range(1, ZETA_TERMS + 1))
    # Euler-Maclaurin for the rest, k > n: the integral n^(1-s)/(s-1),
    # minus half the last added term, plus s / (12 n^(s+1)).
    return head + 1 / (n ** (s - 1) * (s - 1)) - 0.5 / n**s + s / (12 * n ** (s + 1))


def _draw_key(rng: random.Random) -> LcgKey:
    """Draws a key as the secret-modulus key is drawn, without the period check."""
    # mu uniform strictly between 2^31 and 2^32.
    modulus = rng.randrange(SECRET_MODULUS_MIN + 1, MAX_MODULUS)
    # alpha uniform in [2, mu - 1] and coprime to mu (alpha = 1 is excluded).
    multiplier = rng.randrange(2, modulus)
    while gcd(multiplier, modulus) != 1:
        multiplier = rng.randrange(2, modulus)
    return LcgKey(multiplier, rng.randrange(modulus), modulus, rng.randrange(modulus))


def gcd_of_terms(key: LcgKey, terms: int) -> int:
    """Returns the gcd of Delta_i * Delta_{i+2} - Delta_{i+1}^2 for i < `terms`."""
    if terms < 2:
        raise CipherError(f"the gcd needs at least 2 terms, not {terms}")
    # h terms need Delta_0 .. Delta_{h+1}, so h + 3 words.
    words = lcg_words(key, 0, terms + 3)
    delta = [words[i + 1] - words[i] for i in range(terms + 2)]
    result = 0
    for i in range(terms):
        result = gcd(result, delta[i] * delta[i + 2] - delta[i + 1] ** 2)
    return result


def gcd_rate(terms: int, trials: int, seed: int) -> GcdRate:
    """Counts the keys whose gcd of `terms` terms is exactly g * mu."""
    rng = random.Random(seed)
    exact = 0
    for _ in range(trials):
        key = _draw_key(rng)
        # g = gcd(Delta_0, mu): the part of mu the first difference shares.
        words = lcg_words(key, 0, 2)
        shared = gcd(words[1] - words[0], key.modulus)
        exact += gcd_of_terms(key, terms) == shared * key.modulus
    return GcdRate(terms, trials, exact, 1 / zeta(terms))


def gap_sentence(differences: Sequence[float]) -> str:
    """Says how the measured rates sit against 1/zeta(h), from the differences."""
    # measured - 1/zeta(h) for h = 2, 3, ...: only claim what the rows show.
    below = all(d < 0 for d in differences)
    sizes = [abs(d) for d in differences]
    closing = all(a > b for a, b in zip(sizes, sizes[1:], strict=False))
    if below and closing:
        return (
            "In every row the measured rate is below 1/zeta(h), "
            "and the gap shrinks as h grows."
        )
    if below:
        return "In every row the measured rate is below 1/zeta(h)."
    return "The measured rate is not below 1/zeta(h) in every row."
