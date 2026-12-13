"""Checks for which archive each disk image holds."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import VaultError
from app.logging_setup import Logger
from app.vault.contents import ADDITION, archives, read_addition


def test_snapshots_share_every_sector_before_the_note(
    sample_folder: Path, sample_addition: Path, log: Logger
) -> None:
    # Property: snapshot 2 is snapshot 1 with the note over its end zeros,
    # same length, every earlier byte unchanged.
    plain = archives("snapshot", sample_folder, sample_addition, log=log)
    first, second = plain["snapshot-1"], plain["snapshot-2"]
    assert len(first) == len(second)
    changed = next(
        i for i, (a, b) in enumerate(zip(first, second, strict=True)) if a != b
    )
    assert first[:changed] == second[:changed]
    assert first[changed:] == bytes(len(first) - changed)
    assert read_addition(sample_addition) in second


def test_otp_and_repeat_hold_the_folder_alone(
    sample_folder: Path, sample_addition: Path, log: Logger
) -> None:
    # Property: one image each, the same packed folder, no note.
    otp = archives("otp", sample_folder, sample_addition, log=log)
    repeat = archives("repeat", sample_folder, sample_addition, log=log)
    assert otp["otp"] == repeat["repeat"]
    assert ADDITION.encode() not in otp["otp"]


def test_unknown_target_and_missing_note_are_refused(
    sample_folder: Path, tmp_path: Path, log: Logger
) -> None:
    # Property: a target the vault does not seal, or no note, is a VaultError.
    with pytest.raises(VaultError):
        archives("other", sample_folder, tmp_path, log=log)
    with pytest.raises(VaultError):
        archives("snapshot", sample_folder, tmp_path, log=log)
