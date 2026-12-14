"""Lecture step: how Alice picks the key of an LCG with a secret modulus.

The rule is written once, over a function that returns a random integer
below n, so the key generator (operating-system bytes) and the theory
step (a seeded generator) pick keys the same way.
"""

from __future__ import annotations

from collections.abc import Callable
from math import gcd

from app.errors import CipherError
from app.generators.lcg import MAX_MODULUS, LcgKey
from app.tuning import SECRET_MODULUS_MIN

# Returns a uniform integer in 0 .. n - 1 for the n it is given.
type Below = Callable[[int], int]

# A modulus has many coprime multipliers (about half of all residues at
# the worst), so this many tries only runs out for a broken source.
MAX_MULTIPLIER_DRAWS = 10_000


def draw_secret_lcg(below: Below) -> LcgKey:
    """Draws mu, alpha, beta and rho_0 as Alice does for a secret modulus."""
    # mu uniform strictly between 2^31 and 2^32, so it needs the full
    # four-byte word: 2^31 + 1 .. 2^32 - 1.
    modulus = SECRET_MODULUS_MIN + 1 + below(MAX_MODULUS - SECRET_MODULUS_MIN - 1)
    # alpha uniform in [2, mu - 1] with gcd(alpha, mu) = 1, so the update
    # can be run backwards. alpha = 1 is excluded: all differences of
    # states would be equal and the modulus could not be found.
    for _ in range(MAX_MULTIPLIER_DRAWS):
        multiplier = 2 + below(modulus - 2)
        if gcd(multiplier, modulus) == 1:
            break
    else:
        raise CipherError("no multiplier coprime to the modulus in the draws given")
    # beta and rho_0 uniform in [0, mu - 1].
    return LcgKey(multiplier, below(modulus), modulus, below(modulus))
