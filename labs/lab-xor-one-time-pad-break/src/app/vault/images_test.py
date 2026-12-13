"""Checks for disk image files and folder fingerprints."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from app.errors import VaultError
from app.logging_setup import Logger
from app.vault.images import IMAGE_NAMES, file_digests, read_image, write_image


def test_image_round_trips_under_its_name(tmp_path: Path, log: Logger) -> None:
    # Property: a written image reads back identical, under its own name.
    path = write_image(tmp_path, "snapshot-2", b"abc", log=log)
    assert path.name == "disk-snapshot-2.img"
    assert read_image(tmp_path, "snapshot-2", log=log) == b"abc"


def test_the_four_images_have_distinct_names() -> None:
    # Property: one file per image, none overwrites another.
    assert set(IMAGE_NAMES) == {"otp", "snapshot-1", "snapshot-2", "repeat"}
    assert len(set(IMAGE_NAMES.values())) == 4


@pytest.mark.parametrize(
    ("name", "step"), [("otp", "otp"), ("snapshot-1", "snapshot"), ("repeat", "disk")]
)
def test_missing_image_names_its_own_step(
    tmp_path: Path, log: Logger, name: str, step: str
) -> None:
    # Property: a missing image says which `make` step writes it.
    with pytest.raises(VaultError, match=f"make {step}"):
        read_image(tmp_path, name, log=log)


def test_digests_cover_nested_files(tmp_path: Path) -> None:
    # Property: every regular file is listed by relative name with its SHA-256.
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.txt").write_bytes(b"hi")
    assert file_digests(tmp_path) == {"sub/a.txt": hashlib.sha256(b"hi").hexdigest()}


def test_unwritable_image_folder_is_a_vault_error(tmp_path: Path, log: Logger) -> None:
    # Property: a file where the folder should be is a named failure, not an OSError.
    blocker = tmp_path / "disk"
    blocker.write_text("a file, not a folder")
    with pytest.raises(VaultError, match="cannot write disk-otp.img"):
        write_image(blocker, "otp", b"abc", log=log)


def test_unreadable_image_is_a_vault_error(
    tmp_path: Path, log: Logger, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Property: an unreadable image is a named failure that says to reseal.
    write_image(tmp_path, "otp", b"abc", log=log)

    def refuse(_self: Path) -> bytes:
        """Stands in for a read the operating system refuses."""
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "read_bytes", refuse)
    with pytest.raises(VaultError, match="make otp"):
        read_image(tmp_path, "otp", log=log)
