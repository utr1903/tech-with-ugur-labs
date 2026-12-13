"""Checks for Eve's two attacks on the disk images, run through the commands."""

from __future__ import annotations

import pytest

from app.attacks.findings import DiskFinding, read_finding
from app.attacks.snapshot_diff import SnapshotFinding
from app.commands.invoke import Invoke
from app.keys.store import load_pad
from app.logging_setup import Logger
from app.settings import Settings
from app.vault.images import IMAGE_NAMES, write_image
from app.vault.sectors import SECTOR

_SEED = 4


@pytest.mark.parametrize(
    ("target", "step"), [("snapshot", "snapshot"), ("disk", "disk")]
)
def test_without_its_image_one_line_names_the_make_step(
    target: str,
    step: str,
    settings: Settings,
    invoke: Invoke,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: no image gives one reader line naming the step to run.
    assert invoke(settings, "break", target) == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1, out
    assert f"make {step}" in out


def test_break_snapshot_prints_the_added_note_in_clear(
    settings: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: the sectors, the name and the note itself reach the reader.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "snapshot")
    capsys.readouterr()
    assert invoke(settings, "break", "snapshot") == 0
    out = capsys.readouterr().out
    note = (settings.sample_addition_dir / "new-entry.txt").read_text()
    finding = read_finding("snapshot", settings.findings_dir, log=log)
    assert isinstance(finding, SnapshotFinding)
    assert finding.content == note.encode()
    assert "new-entry.txt" in out
    assert note.splitlines()[0] in out
    assert all(str(n) in out for n in finding.changed_sectors)


def test_break_disk_finds_the_same_key_by_both_routes(
    settings: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: both keys equal the real one, appear in hex and are said to agree.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "repeat")
    capsys.readouterr()
    assert invoke(settings, "break", "disk") == 0
    out = capsys.readouterr().out
    truth = load_pad("repeat-disk", settings.keys_dir, log=log)
    finding = read_finding("disk", settings.findings_dir, log=log)
    assert isinstance(finding, DiskFinding)
    assert finding.key == truth
    assert finding.padding_key == truth
    assert finding.length == len(truth) and finding.confident
    assert out.count(truth.hex()) == 2
    assert "agree" in out and "dropped" in out and "<-" in out


def test_break_disk_on_a_pad_used_once_finds_nothing_and_says_so(
    settings: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: under a pad used once neither route finds a key, and the
    # command still exits 0 with a finding that is not confident.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "otp")
    # Place the one-time image where the attack looks for the repeat image.
    once = settings.disk_dir / IMAGE_NAMES["otp"]
    (settings.disk_dir / IMAGE_NAMES["repeat"]).write_bytes(once.read_bytes())
    capsys.readouterr()
    assert invoke(settings, "break", "disk") == 0
    out = capsys.readouterr().out
    finding = read_finding("disk", settings.findings_dir, log=log)
    assert isinstance(finding, DiskFinding)
    assert not finding.confident
    assert finding.padding_key is None
    assert "not confident" in out
    assert "do not agree" in out and "no padding key" in out


def test_break_snapshot_shows_a_hostile_name_safely(
    settings: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: control bytes in a recovered name never reach the terminal,
    # and the output says sectors count from 0.
    header = bytearray(SECTOR)
    header[:9] = b"a\x1b[31mb.t"
    header[124:136] = b"00000000000\0"
    header[257:262] = b"ustar"
    second = bytes(header) + bytes(SECTOR)
    write_image(settings.disk_dir, "snapshot-1", bytes(2 * SECTOR), log=log)
    write_image(settings.disk_dir, "snapshot-2", second, log=log)
    capsys.readouterr()
    assert invoke(settings, "break", "snapshot") == 0
    out = capsys.readouterr().out
    assert "\x1b" not in out
    assert "a.[31mb.t" in out
    assert "from 0" in out
