"""Steps 1 and 2 of the lecture: the LCG rebuilt from consecutive words.

Differences of states follow Delta_{i+1} = alpha * Delta_i (mod mu),
because beta cancels. With mu known (2^32 in step 1) that is a linear
congruence for alpha. With mu secret (step 2) every term
Delta_i * Delta_{i+2} - Delta_{i+1}^2 is a multiple of mu, so the gcd
of a few terms is mu times a small cofactor, which the four-byte word
and the known words pin down.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from math import gcd

from app.arith.modular import inverse, solve_congruence
from app.errors import AttackError
from app.generators.lcg import MAX_MODULUS, LcgKey
from app.tuning import (
    COFACTOR_CAP,
    MIN_PUBLIC_WORDS,
    MIN_SECRET_WORDS,
    SECRET_MODULUS_MIN,
)


@dataclass(frozen=True)
class ModulusTrace:
    """What the gcd step produced: terms combined, their gcd, the modulus."""

    terms: int
    gcd: int
    modulus: int | None  # None: no divisor of the gcd was accepted


@dataclass(frozen=True)
class LcgSolution:
    """The solved generator, up to the multipliers that all act alike."""

    modulus: int  # mu
    multiplier: int  # alpha, the smallest that fits and is coprime to mu
    increment: int  # beta = (w_1 - alpha * w_0) mod mu
    multipliers: int  # how many alpha in 0..mu-1 fit the congruences


def _too_few(words: Sequence[int], needed: int) -> None:
    """Refuses fewer words than a solver needs, in one reader line."""
    if len(words) < needed:
        raise AttackError(
            f"{len(words)} known words are fewer whole words than the solver "
            f"needs ({needed})"
        )


def differences(words: Sequence[int]) -> list[int]:
    """Returns Delta_i = w_{i+1} - w_i as integers, which may be negative."""
    return [b - a for a, b in pairwise(words)]


def _multiplier_class(deltas: Sequence[int], modulus: int) -> tuple[int, int] | None:
    """Solves Delta_{i+1} = alpha * Delta_i (mod mu) for every i at once.

    Returns (a, m): the solutions are exactly alpha = a (mod m). None if
    the congruences contradict each other.
    """
    # Start from "any alpha" (a = 0 modulo m = 1) and narrow the class
    # one congruence at a time.
    a, m = 0, 1
    for before, after in pairwise(deltas):
        # alpha = a + m * t turns Delta_{i+1} = alpha * Delta_i into
        # (Delta_i * m) * t = Delta_{i+1} - Delta_i * a (mod mu).
        solved = solve_congruence(before * m, after - before * a, modulus)
        if solved is None:
            return None
        t0, step = solved
        # t = t0 (mod step) gives alpha = a + m * t0 (mod m * step).
        a = (a + m * t0) % modulus
        m = gcd(m * step, modulus)
        a %= m
    return a, m


def solve_parameters(words: Sequence[int], modulus: int) -> LcgSolution | None:
    """Solves alpha and beta modulo `modulus` from consecutive words.

    Returns None if the recurrence cannot hold on every word given.
    """
    _too_few(words, MIN_PUBLIC_WORDS)
    # Every state is a residue of mu, so a word at or above it rules mu out.
    if max(words) >= modulus:
        return None
    deltas = differences(words)
    found = _multiplier_class(deltas, modulus)
    # alpha must be coprime to mu (Alice's key rule, so the generator runs
    # backwards); with gcd(a, m) > 1 no alpha in the class is.
    if found is None or gcd(found[0], found[1]) != 1:
        return None
    a, m = found
    # Every alpha in the class gives the same keystream from this state;
    # Eve takes the smallest one coprime to mu so she can step back.
    multiplier = next(
        alpha for alpha in range(a, modulus, m) if gcd(alpha, modulus) == 1
    )
    # beta = (rho_{q+2} - alpha * rho_{q+1}) mod mu
    increment = (words[1] - multiplier * words[0]) % modulus
    return LcgSolution(modulus, multiplier, increment, modulus // m)


def _candidate_range(g: int, words: Sequence[int]) -> range:
    """Returns the cofactors k for which g / k fits the secret modulus's range."""
    # mu lies strictly between 2^31 and 2^32 (the public format) and above
    # every known word, so d = g / k must satisfy lo <= d <= hi.
    lo = max(max(words) + 1, SECRET_MODULUS_MIN + 1)
    hi = MAX_MODULUS - 1
    # k_min = ceil(g / hi), k_max = floor(g / lo): the largest d comes first.
    return range(-(-g // hi), g // lo + 1)


def recover_modulus(words: Sequence[int]) -> ModulusTrace:
    """Finds the secret mu from consecutive words by a gcd of terms."""
    _too_few(words, MIN_SECRET_WORDS)
    deltas = differences(words)
    # t_i = Delta_i * Delta_{i+2} - Delta_{i+1}^2 is a multiple of mu.
    terms = [
        deltas[i] * deltas[i + 2] - deltas[i + 1] ** 2 for i in range(len(deltas) - 2)
    ]
    g = gcd(*terms)
    # All terms zero says nothing about mu (alpha = 1 gives that).
    if g == 0:
        return ModulusTrace(len(terms), g, None)
    cofactors = _candidate_range(g, words)
    # Too many cofactors to try means the gcd still carries a large extra
    # factor; more known words would shrink it.
    if len(cofactors) > COFACTOR_CAP:
        return ModulusTrace(len(terms), g, None)
    # The first divisor under which the recurrence holds on every word,
    # with a multiplier coprime to it, is taken: the largest such d.
    for k in cofactors:
        if g % k == 0 and solve_parameters(words, g // k) is not None:
            return ModulusTrace(len(terms), g, g // k)
    return ModulusTrace(len(terms), g, None)


def rewind_lcg(solution: LcgSolution, word: int, index: int) -> LcgKey:
    """Steps back from keystream word `index` (rho_{index+1}) to rho_0."""
    mu = solution.modulus
    # alpha is coprime to mu, so its inverse exists; computed once.
    back = inverse(solution.multiplier, mu)
    state = word
    # rho_i = alpha^-1 * (rho_{i+1} - beta) mod mu, index + 1 times.
    for _ in range(index + 1):
        state = (back * (state - solution.increment)) % mu
    return LcgKey(solution.multiplier, solution.increment, mu, state)
