"""Checks for reading the key from the archive's zero padding."""

from __future__ import annotations

import pytest

from app.attacks.zero_padding import key_from_padding
from app.errors import AttackError
from app.vault.sectors import SECTOR, apply_repeat


def test_every_length_gives_the_exact_key_on_seed_1(
    repeat_keys: dict[int, bytes], archive: bytes
) -> None:
    # Property: the last sector is the key repeated, so its period is the key.
    for length, key in repeat_keys.items():
        assert key_from_padding(apply_repeat(archive, key)) == key, length


@pytest.mark.parametrize("seed", range(1, 6))
def test_the_scenario_key_is_exact_on_seeds_1_to_5(
    seed: int, scenario_keys: dict[int, bytes], archive: bytes
) -> None:
    # Property: the key the seed draws is read from the padding exactly.
    key = scenario_keys[seed]
    assert key_from_padding(apply_repeat(archive, key)) == key


def test_a_pad_used_once_has_no_short_period(one_time_image: bytes) -> None:
    # Property: a random last sector shows no repeating key.
    assert key_from_padding(one_time_image) is None


def test_an_empty_or_partial_image_is_refused() -> None:
    # Property: input the vault could not have written is an AttackError.
    with pytest.raises(AttackError):
        key_from_padding(b"")
    with pytest.raises(AttackError):
        key_from_padding(bytes(SECTOR - 1))
