"""Checks for Eve's disk break, run through the command on sealed images."""

from __future__ import annotations

import hashlib
import json

import pytest

from app.attacks.disk_break import DiskFinding, ImageFinding
from app.attacks.findings import read_finding
from app.attacks.findings_codec import decode
from app.commands.break_disk_show import show_archive
from app.commands.invoke import Invoke
from app.generators.lfsr import LfsrKey
from app.keys.store import load_key
from app.keystream.generator import keystream
from app.logging_setup import Logger
from app.settings import Settings
from app.tuning import LFSR_LENGTHS, ZERO_TAIL_BYTES
from app.vault.archive import pack_folder
from app.vault.images import IMAGE_KEYS, IMAGE_NAMES, file_digests

_VERDICTS = ("fails", "secure", "unbreakable")


def test_without_images_one_line_names_the_seal_step(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: breaking before sealing gives one reader line naming `make disk`.
    assert invoke(settings, "break", "disk") == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1, out
    assert "make disk`" in out


@pytest.mark.parametrize("seed", range(1, len(LFSR_LENGTHS) + 1))
def test_both_images_are_read_to_the_first_byte(
    seed: int,
    settings: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: for each register length both images decrypt to the
    # vault's archive, the start states equal the keys', and the output
    # shows the public fact, the walk back and the check on the magic.
    assert invoke(settings, "keys", "--seed", str(seed)) == 0
    assert invoke(settings, "seal", "disk") == 0
    images = {
        name: (settings.disk_dir / IMAGE_NAMES[name]).read_bytes()
        for name in ("lcg", "lfsr")
    }
    capsys.readouterr()
    assert invoke(settings, "break", "disk") == 0
    out = capsys.readouterr().out
    finding = decode("disk", read_finding("disk", settings.findings_dir, log=log))
    assert isinstance(finding, DiskFinding)
    archive = pack_folder(settings.sample_dir, log=log)
    digest = hashlib.sha256(archive).hexdigest()
    names = tuple(sorted(file_digests(settings.sample_dir)))
    for name, found in (("lcg", finding.lcg), ("lfsr", finding.lfsr)):
        truth = load_key(IMAGE_KEYS[name], settings.keys_dir, log=log)
        assert found.archive_sha256 == digest
        assert found.files == names and found.magic_ok
        assert found.key is not None
        assert keystream(found.key, 0, 4096) == keystream(truth, 0, 4096)
        # Eve's read-only view: the image is exactly as the vault wrote it.
        assert (settings.disk_dir / IMAGE_NAMES[name]).read_bytes() == images[name]
    assert out.count(digest) == 2
    assert out.count("The first header's magic reads ustar: yes") == 2
    assert "the first 32 of them" in out
    assert f"the last {ZERO_TAIL_BYTES} bytes of the image" in out
    assert "Running the generator backwards from sector 57 to sector 0" in out
    assert "rho_i = alpha^-1 * (rho_{i+1} - beta) mod mu" in out
    assert "sigma_i = sigma_{i+L} XOR" in out
    assert f"2L = {2 * LFSR_LENGTHS[seed - 1]} bits (taps and state)" in out
    assert "key: 128 bits (mu, alpha, beta, rho_0)" in out
    assert "known keystream used: 1024 bytes" in out
    assert not [v for v in _VERDICTS if v in out.lower()]


def test_the_sample_sectors_descend_and_show_text(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: three sample sectors per image, numbered from high to
    # low, with non-printable bytes shown as dots.
    assert invoke(settings, "keys", "--seed", "1") == 0
    assert invoke(settings, "seal", "disk") == 0
    capsys.readouterr()
    assert invoke(settings, "break", "disk") == 0
    lines = [ln.split() for ln in capsys.readouterr().out.splitlines()]
    sectors = [int(ln[1]) for ln in lines if ln[:1] == ["sector"] and len(ln) > 2]
    assert len(sectors) == 6
    for half in (sectors[:3], sectors[3:]):
        assert half == sorted(half, reverse=True) and half[-1] == 0


def test_a_second_break_writes_the_same_file(
    settings: Settings, invoke: Invoke
) -> None:
    # Property: no clock and no entropy, so the finding is byte-identical.
    assert invoke(settings, "keys", "--seed", "2") == 0
    assert invoke(settings, "seal", "disk") == 0
    assert invoke(settings, "break", "disk") == 0
    path = settings.findings_dir / "disk.json"
    first = path.read_bytes()
    assert invoke(settings, "break", "disk") == 0
    assert path.read_bytes() == first


def test_a_hash_counter_image_gives_no_key_for_either_solver(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the control image fed to both solvers is not accepted by
    # either; the command still finishes, with keys null and digests empty.
    assert invoke(settings, "keys", "--seed", "1") == 0
    assert invoke(settings, "seal", "control") == 0
    control = (settings.disk_dir / IMAGE_NAMES["control"]).read_bytes()
    (settings.disk_dir / IMAGE_NAMES["lcg"]).write_bytes(control)
    (settings.disk_dir / IMAGE_NAMES["lfsr"]).write_bytes(control)
    capsys.readouterr()
    assert invoke(settings, "break", "disk") == 0
    out = capsys.readouterr().out
    assert out.count("No generator was accepted: nothing decrypted") == 2
    assert "Not accepted: the register found has length" in out
    assert not [v for v in _VERDICTS if v in out.lower()]
    payload = json.loads((settings.findings_dir / "disk.json").read_text("utf-8"))
    for family in ("lcg", "lfsr"):
        assert payload[family]["key"] is None
        assert (
            payload[family]["archive_sha256"] == "" and payload[family]["files"] == []
        )
        assert payload[family]["multipliers"] == 0 and not payload[family]["magic_ok"]


def test_file_names_are_printed_without_terminal_escapes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a name holding an escape byte is shown with a dot instead,
    # so a decrypted archive cannot send control sequences to the terminal.
    key = LfsrKey(3, 0b1011, 1)
    finding = ImageFinding("lfsr", key, 1, "00" * 32, ("\x1b[2Jnotes.txt",), True)
    show_archive(finding)
    out = capsys.readouterr().out
    assert "\x1b" not in out
    assert "1: .[2Jnotes.txt" in out
