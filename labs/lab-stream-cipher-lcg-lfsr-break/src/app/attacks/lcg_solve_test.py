"""Checks for solving the LCG from its keystream words, with and without mu."""

from __future__ import annotations

import random
from collections import Counter
from math import gcd

import pytest

from app.attacks.known import whole_words
from app.attacks.lcg_solve import (
    LcgSolution,
    differences,
    recover_modulus,
    rewind_lcg,
    solve_parameters,
)
from app.errors import AttackError
from app.generators.hashctr import HashKey, hash_bytes
from app.generators.lcg import MAX_MODULUS, LcgKey, lcg_bytes, lcg_words
from app.generators.lcg_draw import draw_secret_lcg
from app.keys.draw import draw_lcg_public
from app.net.format import HEADER

# Header-sized keystream, as Eve gets it from one message at each alignment.
_ALIGNMENTS = range(4)


def _header_words(key: LcgKey | HashKey, offset: int) -> tuple[int, tuple[int, ...]]:
    """Returns the whole words under a header that starts at `offset`."""
    if isinstance(key, LcgKey):
        z = lcg_bytes(key, offset, len(HEADER))
    else:
        z = hash_bytes(key, offset, len(HEADER))
    return whole_words(z, offset)


def _secret_keys() -> list[LcgKey]:
    """50 keys drawn by Alice's secret-modulus rule from a fixed test seed."""
    rng = random.Random("secret-modulus-keys")
    return [draw_secret_lcg(rng.randrange) for _ in range(50)]


@pytest.mark.parametrize("offset", _ALIGNMENTS)
def test_the_secret_modulus_and_start_come_back_from_the_header(offset: int) -> None:
    # Property: mu and rho_0 exact, alpha right modulo mu / g, and the
    # rebuilt key makes the same keystream from byte 0.
    for key in _secret_keys():
        first, words = _header_words(key, offset)
        trace = recover_modulus(words)
        assert trace.modulus == key.modulus
        solution = solve_parameters(words, trace.modulus)
        assert solution is not None
        assert solution.multipliers == gcd(words[1] - words[0], key.modulus)
        step = key.modulus // solution.multipliers
        assert (solution.multiplier - key.multiplier) % step == 0
        rebuilt = rewind_lcg(solution, words[0], first)
        assert rebuilt.start == key.start
        assert lcg_bytes(rebuilt, 0, 256) == lcg_bytes(key, 0, 256)


def _key_with_shared_factor() -> LcgKey:
    """A key whose first difference shares exactly the factor 6 with mu."""
    # mu = 6 * 357913943 lies between 2^31 and 2^32; alpha = 48271 is
    # coprime to it. beta is chosen so Delta_0 = rho_1 - rho_0 = 6 * 1000003.
    modulus, multiplier, start = 6 * 357_913_943, 48_271, 123_456_789
    increment = (start + 6 * 1_000_003 - multiplier * start) % modulus
    return LcgKey(multiplier, increment, modulus, start)


def test_a_shared_factor_gives_several_multipliers_and_the_same_keystream() -> None:
    # Property: g = gcd(Delta_0, mu) = 6 multipliers fit, the one Eve
    # takes regenerates Alice's keystream, and rho_0 is exact.
    key = _key_with_shared_factor()
    first, words = _header_words(key, 3)
    assert gcd(words[1] - words[0], key.modulus) == 6
    trace = recover_modulus(words)
    assert trace.modulus == key.modulus
    solution = solve_parameters(words, key.modulus)
    assert solution is not None
    assert solution.multipliers == 6
    rebuilt = rewind_lcg(solution, words[0], first)
    assert rebuilt.start == key.start
    assert lcg_bytes(rebuilt, 0, 4096) == lcg_bytes(key, 0, 4096)


def test_the_gcd_carries_the_shared_factor_worked_example() -> None:
    # Property: for the key above, from the first 16 words, the gcd of the
    # 13 terms is 6 * mu = 12884901948, not mu; Eve tries the cofactors
    # k = 4, 5, 6 (the only ones that put gcd / k between 2^31 and 2^32),
    # rejects 12884901948 / 4 because the recurrence fails there, skips 5
    # (no divisor) and lands on mu at k = 6.
    key = _key_with_shared_factor()
    words = lcg_words(key, 0, 16)
    trace = recover_modulus(words)
    assert (trace.terms, trace.gcd) == (13, 6 * key.modulus)
    assert trace.gcd == 12_884_901_948
    assert trace.modulus == key.modulus == 2_147_483_658
    # The bounds: gcd / 3 is above every four-byte word, gcd / 7 below 2^31,
    # and gcd / k lies strictly between 2^31 and 2^32 for k = 4, 5, 6.
    assert trace.gcd // 3 >= 2**32 and trace.gcd // 7 <= 2**31
    assert all(2**31 < trace.gcd // k < 2**32 for k in (4, 5, 6))
    assert trace.gcd % 4 == 0 and trace.gcd % 5 != 0
    assert solve_parameters(words, trace.gcd // 4) is None


def test_the_public_modulus_worked_example() -> None:
    # Property: modulo 2^8 with alpha = 77, beta = 29, rho_0 = 200 the
    # words are 69, 222, 227; Delta_0 = 153 is odd, its inverse is 169,
    # alpha = 5 * 169 mod 256 = 77 and beta = 29, and one step back from
    # rho_1 gives rho_0 = 200.
    key = LcgKey(77, 29, 256, 200)
    words = lcg_words(key, 0, 5)
    assert words == (69, 222, 227, 100, 49)
    assert differences(words) == [153, 5, -127, -51]
    solution = solve_parameters(words[:3], 256)
    assert solution == LcgSolution(256, 77, 29, 1)
    assert rewind_lcg(solution, words[0], 0) == key


@pytest.mark.parametrize("offset", _ALIGNMENTS)
def test_the_public_modulus_gives_the_exact_key(offset: int) -> None:
    # Property: with mu = 2^32 the differences are odd, so one multiplier
    # fits and alpha, beta and rho_0 are exactly Alice's.
    rng = random.Random("public-modulus-keys")
    for _ in range(50):
        key = draw_lcg_public(rng.randbytes)
        first, words = _header_words(key, offset)
        solution = solve_parameters(words[:3], MAX_MODULUS)
        assert solution is not None
        assert solution.multipliers == 1
        assert (solution.multiplier, solution.increment) == (
            key.multiplier,
            key.increment,
        )
        assert rewind_lcg(solution, words[0], first) == key


def test_the_control_keystream_fits_no_lcg() -> None:
    # Property: header words of the hash counter give no modulus and no
    # multiplier modulo 2^32 that holds on every word.
    rng = random.Random("control-keys")
    for _ in range(20):
        key = HashKey(rng.randbytes(32))
        _, words = _header_words(key, 0)
        assert recover_modulus(words).modulus is None
        assert solve_parameters(words, MAX_MODULUS) is None


def test_too_few_words_are_refused_with_a_reader_line() -> None:
    # Property: below the solvers' minimum the reader is told, not given a guess.
    key = _secret_keys()[0]
    _, words = _header_words(key, 0)
    with pytest.raises(AttackError, match="fewer whole words than the solver needs"):
        recover_modulus(words[:4])
    with pytest.raises(AttackError, match="fewer whole words than the solver needs"):
        solve_parameters(words[:2], MAX_MODULUS)


def test_a_word_at_or_above_the_modulus_rules_it_out() -> None:
    # Property: a state is a residue of mu, so a larger word means another mu.
    assert solve_parameters((5, 7, 11), 10) is None


def _words_needed(key: LcgKey) -> int:
    """The fewest whole words from which the gcd rule returns the key's mu."""
    words = lcg_words(key, 0, 15)
    for count in range(5, 16):
        if recover_modulus(words[:count]).modulus == key.modulus:
            return count
    return 16


def test_how_many_whole_words_the_gcd_rule_needs_on_20000_seeded_keys() -> None:
    # Property: the measurement the README and MATHS.md quote. On 20,000
    # keys drawn as alice draws mu, alpha, beta and rho_0 (without her
    # period check), from a fixed seed, five words give mu for most keys,
    # a few need more, one needs 11, and every key is solved from 15
    # words, the fewest a header holds.
    rng = random.Random("words-needed")
    needed = Counter(
        _words_needed(draw_secret_lcg(rng.randrange)) for _ in range(20_000)
    )
    assert sorted(needed.items()) == [
        (5, 19_213),
        (6, 603),
        (7, 148),
        (8, 20),
        (9, 7),
        (10, 8),
        (11, 1),
    ]
