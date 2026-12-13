"""Fixtures for the disk attack tests: real images under fixed test keys.

The images are built with the vault's own functions over the real sample
folder, so the attacks are tried on exactly what the lecture seals. Only
tests use the truth (the keys and plaintexts); the attacks never see it.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from pathlib import Path

import pytest

from app.commands.disk_plan import ADDITION
from app.keys.scenario import draw_scenario
from app.logging_setup import Logger, get_logger
from app.tuning import REPEAT_LENGTHS
from app.vault.archive import append_file, pack_folder
from app.vault.sectors import apply_pad, apply_repeat
from app.xor.periodicity import smallest_period


@pytest.fixture(scope="session")
def archive(sample_folder: Path) -> bytes:
    """The plaintext archive of the sample folder."""
    return pack_folder(sample_folder, log=get_logger())


@pytest.fixture(scope="session")
def addition(sample_addition: Path) -> bytes:
    """The bytes of the file added between the two snapshots."""
    return (sample_addition / ADDITION).read_bytes()


def _draw_key(length: int, rng: random.Random) -> bytes:
    """Draws a key of `length` bytes whose smallest period is `length`."""
    # Redraw until the key does not repeat itself, as the real draw does.
    while True:
        key = rng.randbytes(length)
        if smallest_period(key) == length:
            return key


@pytest.fixture(scope="session")
def repeat_keys() -> dict[int, bytes]:
    """One fixed test key for every length in REPEAT_LENGTHS, all from seed 1."""
    rng = random.Random("repeat-keys:1")
    return {length: _draw_key(length, rng) for length in REPEAT_LENGTHS}


@pytest.fixture(scope="session")
def scenario_keys() -> dict[int, bytes]:
    """A fixed test key for the length each of the seeds 1 to 5 draws."""
    return {
        seed: _draw_key(
            draw_scenario(seed).repeat_length, random.Random(f"scenario-key:{seed}")
        )
        for seed in range(1, 6)
    }


@pytest.fixture(scope="session")
def one_time_image(archive: bytes) -> bytes:
    """The archive under a pad used once, as long as the image itself."""
    return apply_pad(archive, random.Random("one-time").randbytes(len(archive)))


@pytest.fixture
def repeat_image(archive: bytes) -> Callable[[bytes], bytes]:
    """Seals the archive sector by sector under the given short key."""
    return lambda key: apply_repeat(archive, key)


@pytest.fixture
def snapshots(archive: bytes, addition: bytes, log: Logger) -> tuple[bytes, bytes]:
    """Both snapshots sealed under one fixed pad from offset 0."""
    second = append_file(archive, ADDITION, addition, log=log)
    pad = random.Random("snapshot-pad").randbytes(len(archive))
    return apply_pad(archive, pad), apply_pad(second, pad)
