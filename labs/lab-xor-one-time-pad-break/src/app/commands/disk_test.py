"""Checks for sealing and opening the disk images."""

from __future__ import annotations

import dataclasses
import hashlib
from pathlib import Path

import pytest

from app.commands.invoke import Invoke
from app.keys.store import save_pad
from app.logging_setup import Logger
from app.settings import Settings
from app.tuning import DISK_PAD_BYTES
from app.vault.images import IMAGE_NAMES
from app.vault.sectors import apply_pad

_SEED = 6


@pytest.mark.parametrize("target", ["otp", "snapshot", "repeat"])
def test_seal_then_open_round_trips_with_matching_digests(
    settings: Settings,
    invoke: Invoke,
    capsys: pytest.CaptureFixture[str],
    target: str,
) -> None:
    # Property: every image opens to files whose SHA-256 match the originals.
    invoke(settings, "keys", "--seed", str(_SEED))
    assert invoke(settings, "seal", target) == 0
    capsys.readouterr()
    assert invoke(settings, "open", target) == 0
    out = capsys.readouterr().out
    assert "DIFFERS" not in out
    files = len(list(settings.sample_dir.iterdir()))
    images = 2 if target == "snapshot" else 1
    extra = 1 if target == "snapshot" else 0
    assert out.count("matches") == images * files + extra


def test_snapshot_writes_two_images_of_equal_size_that_differ_only_late(
    settings: Settings, invoke: Invoke
) -> None:
    # Property: the snapshots are the same pad over archives that differ
    # only where the new entry was written.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "snapshot")
    one = (settings.disk_dir / IMAGE_NAMES["snapshot-1"]).read_bytes()
    two = (settings.disk_dir / IMAGE_NAMES["snapshot-2"]).read_bytes()
    assert len(one) == len(two)
    first_difference = next(
        i for i, (a, b) in enumerate(zip(one, two, strict=True)) if a != b
    )
    assert first_difference > len(one) - 8192
    assert one[:first_difference] == two[:first_difference]


def test_snapshot_open_checks_the_added_file(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the second snapshot's report lists the added file with its digest.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "snapshot")
    capsys.readouterr()
    invoke(settings, "open", "snapshot")
    out = capsys.readouterr().out
    note = (settings.sample_addition_dir / "new-entry.txt").read_bytes()
    assert "new-entry.txt" in out
    assert hashlib.sha256(note).hexdigest()[:16] in out


def test_seal_reports_sizes_and_never_the_key(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: output names the image, bytes and sectors, and no pad bytes.
    invoke(settings, "keys", "--seed", str(_SEED))
    capsys.readouterr()
    invoke(settings, "seal", "otp")
    out = capsys.readouterr().out
    assert "disk-otp.img" in out and "30720 bytes, 60 sectors" in out
    pad = (settings.keys_dir / "pad-otp-disk.bin").read_bytes()
    assert pad[:16].hex() not in out


def test_otp_image_is_the_archive_under_the_pad(
    settings: Settings, invoke: Invoke
) -> None:
    # Property: the image is the packed folder XOR the first pad bytes.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "otp")
    image = (settings.disk_dir / IMAGE_NAMES["otp"]).read_bytes()
    pad = (settings.keys_dir / "pad-otp-disk.bin").read_bytes()
    assert len(pad) == DISK_PAD_BYTES
    assert apply_pad(image, pad)[257:263] == b"ustar\x00"


def test_a_pad_shorter_than_the_archive_says_so_in_bytes(
    settings: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a short pad is one reader line naming both sizes.
    invoke(settings, "keys", "--seed", str(_SEED))
    save_pad("otp-disk", bytes(1000), settings.keys_dir, log=log)
    capsys.readouterr()
    assert invoke(settings, "seal", "otp") == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and "1000 bytes" in lines[0]


def test_open_a_damaged_image_exits_1(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a flipped byte in an image is reported, not hidden.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "repeat")
    path = settings.disk_dir / IMAGE_NAMES["repeat"]
    data = bytearray(path.read_bytes())
    data[0] ^= 0xFF
    path.write_bytes(bytes(data))
    capsys.readouterr()
    assert invoke(settings, "open", "repeat") == 1
    assert "The command 'open' failed" in capsys.readouterr().out


def test_open_without_image_names_the_step(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a missing image is one reader line naming its `make` step.
    invoke(settings, "keys", "--seed", str(_SEED))
    capsys.readouterr()
    assert invoke(settings, "open", "snapshot") == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and "make snapshot" in lines[0]


def test_snapshot_without_the_added_note_is_a_named_failure(
    settings: Settings,
    invoke: Invoke,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a missing addition is one reader line, not a traceback.
    invoke(settings, "keys", "--seed", str(_SEED))
    empty = tmp_path / "none"
    bare = dataclasses.replace(settings, sample_addition_dir=empty)
    capsys.readouterr()
    assert invoke(bare, "seal", "snapshot") == 1
    assert "new-entry.txt" in capsys.readouterr().out


def test_otp_image_is_sealed_once_per_pad(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a second seal under the same one-time pad refuses and leaves
    # the image byte for byte as it was; new keys allow one seal again.
    invoke(settings, "keys", "--seed", str(_SEED))
    assert invoke(settings, "seal", "otp") == 0
    path = settings.disk_dir / IMAGE_NAMES["otp"]
    first = path.read_bytes()
    capsys.readouterr()
    assert invoke(settings, "seal", "otp") == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert "already sealed" in lines[0] and "never reused" in lines[0]
    assert path.read_bytes() == first
    invoke(settings, "keys", "--seed", str(_SEED))
    capsys.readouterr()
    assert invoke(settings, "seal", "otp") == 0
    assert "already sealed" not in capsys.readouterr().out
    assert path.read_bytes() != first


def test_snapshot_and_repeat_seal_again_on_purpose(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: only the one-time-pad image is guarded; the shortcuts reuse
    # their key by design, so a second seal goes through.
    invoke(settings, "keys", "--seed", str(_SEED))
    for target in ("snapshot", "repeat"):
        assert invoke(settings, "seal", target) == 0
        capsys.readouterr()
        assert invoke(settings, "seal", target) == 0
        assert "already sealed" not in capsys.readouterr().out
