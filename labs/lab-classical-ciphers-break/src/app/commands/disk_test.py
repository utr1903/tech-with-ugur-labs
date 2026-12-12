"""Checks for sealing, opening and breaking the disk images."""

from __future__ import annotations

import pytest

from app.attacks.findings import read_finding
from app.commands.conftest import Invoke
from app.keys.generate import generate_keys
from app.logging_setup import Logger
from app.settings import Settings

_SEED = 6


def test_seal_then_break_disk_writes_both_findings_confirmed(
    settings: Settings, invoke: Invoke, log: Logger
) -> None:
    # Property: Eve recovers both disk keys and the ustar check confirms them.
    invoke(settings, "keys", "--seed", str(_SEED))
    assert invoke(settings, "seal") == 0
    assert invoke(settings, "break", "disk") == 0
    keys = generate_keys(_SEED)
    shift_finding = read_finding("disk-shift", settings.findings_dir, log=log)
    vigenere_finding = read_finding("disk-vigenere", settings.findings_dir, log=log)
    assert shift_finding.key == (keys.disk_shift,)
    assert vigenere_finding.key == keys.disk_vigenere
    assert shift_finding.confident
    assert vigenere_finding.confident
    assert shift_finding.plaintexts == ()


def test_open_reports_every_file_matching(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: opening a sealed image gives back every file with its SHA-256.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal")
    capsys.readouterr()
    assert invoke(settings, "open") == 0
    out = capsys.readouterr().out
    assert "DIFFERS" not in out
    assert out.count("matches") == 2 * len(list(settings.sample_dir.iterdir()))


def test_open_a_damaged_image_exits_1(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a flipped byte in an image is reported, not hidden.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal")
    path = settings.disk_dir / "disk-shift.img"
    data = bytearray(path.read_bytes())
    data[0] ^= 0xFF
    path.write_bytes(bytes(data))
    capsys.readouterr()
    assert invoke(settings, "open") == 1
    assert "The command 'open' failed" in capsys.readouterr().out


def test_break_disk_without_image_names_the_disk_step(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a missing image is one reader line naming `make disk`.
    assert invoke(settings, "break", "disk") == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert "make disk" in lines[0]
