"""Checks for the rules Alice follows to pick each generator's key."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from math import gcd

import pytest

from app.arith.berlekamp_massey import berlekamp_massey
from app.arith.gf2 import is_irreducible
from app.errors import CipherError, KeyStoreError
from app.generators.lcg import LcgKey, hull_dobell
from app.generators.lfsr import LfsrKey, lfsr_bits
from app.keys import draw
from app.keys.conftest import make_entropy
from app.keys.draw import (
    KEY_NAMES,
    Entropy,
    below,
    draw_hash,
    draw_keys,
    draw_lcg_public,
    draw_lcg_secret,
    draw_lfsr,
    returns_within,
)
from app.keys.scenario import Scenario
from app.tuning import LFSR_LENGTHS


def _fixed(values: list[int]) -> Entropy:
    """An entropy source that hands out the given bytes, then raises."""
    stream: Iterator[int] = iter(values)

    def entropy(count: int) -> bytes:
        """Returns the next `count` bytes of the list."""
        return bytes(next(stream) for _ in range(count))

    return entropy


def test_below_stays_in_range_and_reaches_every_value() -> None:
    # Property: rejection sampling covers 0 .. n-1 and never leaves it.
    entropy = make_entropy("below")
    counts = Counter(below(entropy, 6) for _ in range(600))
    assert set(counts) == set(range(6))
    # Roughly uniform: a biased modulo of one byte would still pass a
    # range check, so also bound the spread (100 expected each).
    assert all(60 < c < 140 for c in counts.values())


def test_below_rejects_values_at_or_above_n() -> None:
    # Property: a value out of range is skipped, not folded into range.
    # n = 5 keeps three bits: 7 and 5 are rejected, 3 is taken.
    assert below(_fixed([7, 5, 3]), 5) == 3


def test_below_one_needs_no_entropy() -> None:
    # Property: only 0 is below 1, so nothing is drawn.
    assert below(_fixed([]), 1) == 0
    with pytest.raises(KeyStoreError):
        below(_fixed([]), 0)


def test_public_keys_obey_hull_dobell_and_exclude_the_identity() -> None:
    # Property: mu = 2^32, alpha = 1 mod 4 and not 1, beta odd, full period.
    entropy = make_entropy("public")
    for _ in range(50):
        key = draw_lcg_public(entropy)
        assert key.modulus == 2**32
        assert key.multiplier % 4 == 1 and key.multiplier > 1
        assert key.increment % 2 == 1
        assert hull_dobell(key.multiplier, key.increment, key.modulus)


def test_secret_keys_obey_the_rules() -> None:
    # Property: mu in (2^31, 2^32), alpha coprime and at least 2, residues in range.
    entropy = make_entropy("secret")
    for _ in range(20):
        key = draw_lcg_secret(entropy)
        assert 2**31 < key.modulus < 2**32
        assert 2 <= key.multiplier < key.modulus
        assert gcd(key.multiplier, key.modulus) == 1
        assert not returns_within(key, 2**12)


def test_secret_keys_are_redrawn_while_the_state_returns_to_the_start(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: a key whose state returns within the bound is thrown away
    # and the next draw is used; endless bad draws end in KeyStoreError.
    short_cycle = LcgKey(2, 0, 7, 1)
    long_cycle = LcgKey(3, 1, 2**31 + 11, 5)
    assert returns_within(short_cycle, 3)
    assert not returns_within(short_cycle, 2)
    assert not returns_within(long_cycle, 100)
    draws = iter([short_cycle, short_cycle, long_cycle])
    monkeypatch.setattr(draw, "draw_secret_lcg", lambda _below: next(draws))
    assert draw_lcg_secret(make_entropy("x"), bound=10) == long_cycle
    monkeypatch.setattr(draw, "draw_secret_lcg", lambda _below: short_cycle)
    monkeypatch.setattr(draw, "MAX_REDRAWS", 3)
    with pytest.raises(KeyStoreError, match="no key with a period above 10"):
        draw_lcg_secret(make_entropy("x"), bound=10)


def test_a_zero_state_is_redrawn() -> None:
    # Property: the all-zero state gives an all-zero keystream, so it is not kept.
    # Record the bytes of one draw; the last 8 bytes (L = 61 needs 8) are
    # the state. Replaying them behind eight zero bytes must give the same key.
    source = make_entropy("zero")
    recorded = bytearray()

    def recording(count: int) -> bytes:
        """Passes bytes through while keeping a copy."""
        data = source(count)
        recorded.extend(data)
        return data

    expected = draw_lfsr(61, recording)
    replay = bytes(recorded[:-8]) + bytes(8) + bytes(recorded[-8:])
    assert draw_lfsr(61, _fixed(list(replay))) == expected


@pytest.mark.parametrize("length", LFSR_LENGTHS)
def test_lfsr_keys_are_irreducible_and_have_complexity_l(length: int) -> None:
    # Property: T(X) irreducible of degree L, bit 0 set, and 2L bits show L.
    key = draw_lfsr(length, make_entropy(f"lfsr{length}"))
    assert key.length == length
    assert is_irreducible(key.polynomial)
    assert key.polynomial & 1 == 1 and key.polynomial >> length == 1
    assert 1 <= key.state < 2**length
    bits = lfsr_bits(key, 0, 2 * length)
    assert berlekamp_massey(bits).length == length


def test_hash_keys_are_thirty_two_bytes_of_entropy() -> None:
    # Property: the secret is exactly what the entropy gave.
    assert draw_hash(_fixed(list(range(32)))).secret == bytes(range(32))


def test_draw_keys_names_all_seven_and_uses_the_scenario_length() -> None:
    # Property: seven keys, both LFSR keys of length L, secret disk modulus.
    keys = draw_keys(Scenario(1, 61), make_entropy("all"))
    assert tuple(keys) == KEY_NAMES
    for name in ("lfsr-wire", "lfsr-disk"):
        lfsr = keys[name]
        assert isinstance(lfsr, LfsrKey) and lfsr.length == 61
    public, secret = keys["lcg-wire"], keys["lcg-disk"]
    assert isinstance(public, LcgKey) and public.modulus == 2**32
    assert isinstance(secret, LcgKey) and secret.modulus < 2**32


def test_the_real_secret_draw_keeps_the_state_away_for_the_injected_bound() -> None:
    # Property: with a small bound and no patching, the returned key does
    # not come back to rho_0 within that bound.
    entropy = make_entropy("bound")
    for _ in range(10):
        key = draw_lcg_secret(entropy, bound=2**10)
        assert not returns_within(key, 2**10)


def test_a_source_with_no_coprime_multiplier_ends_in_a_key_store_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: the shared rule's CipherError reaches the reader as a
    # KeyStoreError, with the cause chained.
    monkeypatch.setattr(draw, "draw_secret_lcg", _raise_cipher_error)
    with pytest.raises(KeyStoreError, match="no usable") as caught:
        draw_lcg_secret(make_entropy("x"))
    assert isinstance(caught.value.__cause__, CipherError)


def _raise_cipher_error(_below: object) -> LcgKey:
    """Stands in for the shared rule when it gives up."""
    raise CipherError("no multiplier coprime to the modulus in the draws given")
