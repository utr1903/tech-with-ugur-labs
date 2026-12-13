"""Checks for finding the key length from Hamming distances."""

from __future__ import annotations

import pytest

from app.attacks.distinct import distinct_sectors
from app.attacks.hamming_length import estimate_key_length
from app.errors import AttackError
from app.tuning import MAX_SHIFT
from app.vault.sectors import SECTOR, apply_repeat


def test_every_length_is_found_and_confident_on_seed_1(
    repeat_keys: dict[int, bytes], archive: bytes
) -> None:
    # Property: for each L in REPEAT_LENGTHS the estimate is L, confidently.
    for length, key in repeat_keys.items():
        sectors = distinct_sectors(apply_repeat(archive, key))
        estimate = estimate_key_length(sectors)
        assert (estimate.length, estimate.confident) == (length, True), length
        assert len(estimate.distances) == MAX_SHIFT


@pytest.mark.parametrize("seed", range(1, 6))
def test_the_scenario_length_is_found_on_seeds_1_to_5(
    seed: int, scenario_keys: dict[int, bytes], archive: bytes
) -> None:
    # Property: the length the seed draws is recovered, confidently.
    key = scenario_keys[seed]
    sectors = distinct_sectors(apply_repeat(archive, key))
    estimate = estimate_key_length(sectors)
    assert (estimate.length, estimate.confident) == (len(key), True)


def test_a_pad_used_once_is_not_confident(one_time_image: bytes) -> None:
    # Property: random-looking bytes give no short length and no confidence.
    sectors = distinct_sectors(one_time_image)
    assert len(sectors) == len(one_time_image) // SECTOR
    assert not estimate_key_length(sectors).confident


def test_fewer_than_two_sectors_is_refused() -> None:
    # Property: one sector is too little to pool, said in plain words.
    with pytest.raises(AttackError, match="two sectors"):
        estimate_key_length([bytes(SECTOR)])


def test_a_shift_range_longer_than_a_sector_is_refused() -> None:
    # Property: sectors no longer than the largest shift cannot be compared.
    with pytest.raises(AttackError, match="shift"):
        estimate_key_length([bytes(MAX_SHIFT), bytes(MAX_SHIFT)])
