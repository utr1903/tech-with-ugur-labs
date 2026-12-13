"""Before step 1 of the lecture, `make keys`: how Alice picks a good key.

Every rule below is the answer to "what makes this generator's key
good": Hull-Dobell for the public modulus, a coprime multiplier and a
checked period for the secret one, an irreducible connection polynomial
for the LFSR. The bytes come from an injected `entropy` function (the
operating system's `secrets.token_bytes` in the program, a fixed stream
in tests), and only this module touches randomness.
"""

from __future__ import annotations

from collections.abc import Callable

from app.arith.gf2 import is_irreducible
from app.errors import CipherError, KeyStoreError
from app.generators.hashctr import BLOCK_BYTES, HashKey
from app.generators.lcg import LcgKey, lcg_next
from app.generators.lcg_draw import draw_secret_lcg
from app.generators.lfsr import LfsrKey
from app.keys.scenario import Scenario
from app.keystream.generator import GeneratorKey
from app.tuning import PERIOD_BOUND_WORDS

Entropy = Callable[[int], bytes]

# The names under which the seven keys are stored: three wire keys for
# steps 1 to 3, one for the control, and one disk key per generator.
KEY_NAMES = (
    "lcg-wire",
    "lcg-secret-wire",
    "lfsr-wire",
    "control-wire",
    "lcg-disk",
    "lfsr-disk",
    "control-disk",
)

# A rule that keeps redrawing is stopped here; at the measured rates
# (under 2% for the period, about 1 in L / 2 for the taps) it never fires.
MAX_REDRAWS = 10_000

# The public modulus: the full four-byte word.
_PUBLIC_MODULUS = 2**32


def below(entropy: Entropy, n: int) -> int:
    """Returns a uniform integer in 0 .. n - 1 from `entropy`, by rejection."""
    if n < 1:
        raise KeyStoreError(f"cannot draw an integer below {n}")
    # Only the bits n - 1 needs are kept, so at most half the draws are
    # rejected; taking `value % n` instead would favour small residues.
    bits = (n - 1).bit_length()
    if bits == 0:
        return 0
    size = (bits + 7) // 8
    for _ in range(MAX_REDRAWS):
        value = int.from_bytes(entropy(size), "big") & ((1 << bits) - 1)
        if value < n:
            return value
    raise KeyStoreError("the entropy source keeps giving out-of-range values")


def draw_lcg_public(entropy: Entropy) -> LcgKey:
    """Draws mu = 2^32, alpha = 1 mod 4, beta odd and any rho_0 (Hull-Dobell)."""
    # alpha = 4k + 1 with k >= 1 (alpha = 1 is excluded), below 2^32.
    k = 1 + below(entropy, _PUBLIC_MODULUS // 4 - 1)
    # beta = 2j + 1 is odd, so gcd(beta, 2^32) = 1.
    j = below(entropy, _PUBLIC_MODULUS // 2)
    return LcgKey(
        4 * k + 1, 2 * j + 1, _PUBLIC_MODULUS, below(entropy, _PUBLIC_MODULUS)
    )


def returns_within(key: LcgKey, steps: int) -> bool:
    """Says whether rho_i = rho_0 for some 1 <= i <= `steps`."""
    state = key.start
    # rho_{i+1} = (alpha * rho_i + beta) mod mu, stepped from rho_0.
    for _ in range(steps):
        state = lcg_next(key, state)
        if state == key.start:
            return True
    return False


def draw_lcg_secret(entropy: Entropy, *, bound: int = PERIOD_BOUND_WORDS) -> LcgKey:
    """Draws a secret-modulus key that stays away from rho_0 for `bound` steps."""
    # All four numbers are redrawn together: the lab claims a period
    # longer than `bound` words, and no more.
    for _ in range(MAX_REDRAWS):
        try:
            key = draw_secret_lcg(lambda n: below(entropy, n))
        except CipherError as err:
            raise KeyStoreError(f"no usable secret-modulus key: {err}") from err
        if not returns_within(key, bound):
            return key
    raise KeyStoreError(f"no key with a period above {bound} in {MAX_REDRAWS} draws")


def draw_lfsr(length: int, entropy: Entropy) -> LfsrKey:
    """Draws an irreducible T(X) of degree `length` and a non-zero state."""
    for _ in range(MAX_REDRAWS):
        # T(X) = 1 + tau_1 X + ... + tau_{L-1} X^{L-1} + X^L: the middle
        # taps are uniform, both ends are 1.
        polynomial = (1 << length) | (below(entropy, 1 << (length - 1)) << 1) | 1
        if is_irreducible(polynomial):
            break
    else:
        raise KeyStoreError(f"no irreducible polynomial of degree {length} found")
    # sigma_0 .. sigma_{L-1} uniform, the all-zero window redrawn: it
    # would give a keystream of zeros.
    for _ in range(MAX_REDRAWS):
        state = below(entropy, 1 << length)
        if state != 0:
            return LfsrKey(length, polynomial, state)
    raise KeyStoreError("the entropy source keeps giving a zero state")


def draw_hash(entropy: Entropy) -> HashKey:
    """Draws the 32-byte secret of the control generator."""
    return HashKey(entropy(BLOCK_BYTES))


def draw_keys(scenario: Scenario, entropy: Entropy) -> dict[str, GeneratorKey]:
    """Draws all seven keys of one run; the scenario fixes only the LFSR length."""
    # The disk of step 4 uses a secret-modulus LCG, the harder of the two.
    return {
        "lcg-wire": draw_lcg_public(entropy),
        "lcg-secret-wire": draw_lcg_secret(entropy),
        "lfsr-wire": draw_lfsr(scenario.lfsr_length, entropy),
        "control-wire": draw_hash(entropy),
        "lcg-disk": draw_lcg_secret(entropy),
        "lfsr-disk": draw_lfsr(scenario.lfsr_length, entropy),
        "control-disk": draw_hash(entropy),
    }
