"""Checks for recovering the key one position at a time."""

from __future__ import annotations

import pytest

from app.attacks.distinct import distinct_sectors
from app.attacks.key_bytes import recover_key
from app.errors import AttackError
from app.stats.english import English
from app.vault.sectors import SECTOR, apply_repeat


def test_every_length_gives_the_exact_key_on_seed_1(
    repeat_keys: dict[int, bytes], archive: bytes, english: English
) -> None:
    # Property: for each L the per-position scoring returns the key exactly.
    for length, key in repeat_keys.items():
        sectors = distinct_sectors(apply_repeat(archive, key))
        assert recover_key(sectors, length, english.bytes_model) == key, length


@pytest.mark.parametrize("seed", range(1, 6))
def test_the_scenario_key_is_exact_on_seeds_1_to_5(
    seed: int, scenario_keys: dict[int, bytes], archive: bytes, english: English
) -> None:
    # Property: the key the seed draws is recovered byte for byte.
    key = scenario_keys[seed]
    sectors = distinct_sectors(apply_repeat(archive, key))
    assert recover_key(sectors, len(key), english.bytes_model) == key


@pytest.mark.parametrize("length", [0, SECTOR + 1])
def test_a_length_outside_the_sector_is_refused(length: int, english: English) -> None:
    # Property: a length no sector can hold is a plain error.
    with pytest.raises(AttackError, match="length"):
        recover_key([bytes(SECTOR)], length, english.bytes_model)


def test_no_sectors_is_refused(english: English) -> None:
    # Property: nothing to score is a plain error.
    with pytest.raises(AttackError, match="sector"):
        recover_key([], 8, english.bytes_model)
