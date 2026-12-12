"""Checks for seeded key generation."""

from __future__ import annotations

from app.ciphers.periodicity import smallest_period
from app.keys.generate import generate_control_key, generate_keys


def test_generate_keys_is_deterministic_and_seed_dependent() -> None:
    # Property: one seed always gives the same keys; another seed does not.
    assert generate_keys(5) == generate_keys(5)
    assert generate_keys(5) != generate_keys(6)


def test_key_ranges_hold_for_100_seeds() -> None:
    # Property: every key lies in the range its cipher is defined over.
    for seed in range(100):
        keys = generate_keys(seed)
        assert keys.seed == seed
        assert 1 <= keys.shift <= 25
        assert sorted(keys.substitution) == list(range(26))
        assert 5 <= len(keys.vigenere) <= 12
        assert all(0 <= s <= 25 for s in keys.vigenere)
        assert 1 <= keys.disk_shift <= 255
        assert 8 <= len(keys.disk_vigenere) <= 16
        assert all(0 <= b <= 255 for b in keys.disk_vigenere)


def test_generated_vigenere_keys_have_no_shorter_period() -> None:
    # Property: "the key length" is well defined, so no key repeats itself.
    for seed in range(300):
        keys = generate_keys(seed)
        assert smallest_period(bytes(keys.vigenere)) == len(keys.vigenere)
        assert smallest_period(bytes(keys.disk_vigenere)) == len(keys.disk_vigenere)


def test_control_key_has_requested_length_and_is_repeatable() -> None:
    # Property: the one-time key is as long as asked, in 0..25, and seeded.
    key = generate_control_key(3, 200)
    assert len(key) == 200
    assert all(0 <= s <= 25 for s in key)
    assert key == generate_control_key(3, 200)
    assert key != generate_control_key(4, 200)
