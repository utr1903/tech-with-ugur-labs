"""Checks for the control: every attack against the pad used properly."""

from __future__ import annotations

import random

import pytest

from app.attacks.decoy import DECOY_TEXT, fit
from app.attacks.findings import ControlFinding, read_finding
from app.commands.invoke import Invoke
from app.keys.sent import load_sent
from app.logging_setup import Logger
from app.net.capture import read_capture
from app.settings import Settings
from app.tuning import CONTROL_MAX_ACCURACY
from app.vault.archive import pack_folder
from app.vault.images import IMAGE_NAMES
from app.vault.sectors import apply_repeat
from app.xor.core import xor_bytes


def _run(live: Settings, invoke: Invoke, seed: int) -> None:
    """Draws keys for `seed`, sends and seals under the one-time pad."""
    assert invoke(live, "keys", "--seed", str(seed)) == 0
    assert invoke(live, "send", "otp") == 0
    assert invoke(live, "seal", "otp") == 0


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_every_attack_fails_and_the_decoy_works(
    seed: int,
    live: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: on seeds 1 to 5 the column solve stays at chance, no key
    # length is confident, no padding key exists, and c XOR k' is the decoy.
    _run(live, invoke, seed)
    capsys.readouterr()
    assert invoke(live, "break", "otp") == 0
    out = capsys.readouterr().out
    finding = read_finding("otp", live.findings_dir, log=log)
    assert isinstance(finding, ControlFinding)
    truth = load_sent("otp", live.keys_dir, log=log).messages
    guesses = finding.columns.plaintexts
    assert len(guesses) == len(truth)
    right = sum(
        a == b
        for g, t in zip(guesses, truth, strict=True)
        for a, b in zip(g, t, strict=True)
    )
    assert right / sum(map(len, truth)) <= CONTROL_MAX_ACCURACY
    assert not finding.disk.confident and finding.disk.key == b""
    assert finding.disk.padding_key is None
    first = read_capture(live.capture_dir, "otp")[0].ciphertext
    assert finding.decoy == fit(DECOY_TEXT, len(first))
    assert xor_bytes(first, finding.decoy_key) == finding.decoy
    assert "no key length stands out" in out
    assert "no short period" in out
    assert finding.decoy_key.hex()[:20] in out
    assert "accuracy" not in out and "perfect secrecy" not in out
    # Eve states no verdict she did not compute.
    assert "found nothing" not in out
    assert "2 of 2 checks" in out
    assert "nothing to find" not in out
    assert "came out empty: key length not confident; no short period" in out
    assert "restart steps" not in out and "make break-restart" in out


@pytest.mark.parametrize("missing", ["capture", "image"])
def test_without_the_capture_or_the_image_one_line_names_make_otp(
    missing: str,
    live: Settings,
    invoke: Invoke,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a missing input gives one reader line naming `make otp`.
    _run(live, invoke, 1)
    victim = (
        live.capture_dir / "otp.jsonl"
        if missing == "capture"
        else live.disk_dir / "disk-otp.img"
    )
    victim.unlink()
    capsys.readouterr()
    assert invoke(live, "break", "otp") == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1, out
    assert "make otp" in out


def test_a_confident_length_is_reported_and_the_summary_agrees(
    live: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: with a short repeating key under the otp image name the
    # output says a length stands out, and no line claims otherwise.
    _run(live, invoke, 1)
    archive = pack_folder(live.sample_dir, log=log)
    key = random.Random("control-key").randbytes(13)
    sealed = apply_repeat(archive, key)
    (live.disk_dir / IMAGE_NAMES["otp"]).write_bytes(sealed)
    capsys.readouterr()
    assert invoke(live, "break", "otp") == 0
    out = capsys.readouterr().out
    finding = read_finding("otp", live.findings_dir, log=log)
    assert isinstance(finding, ControlFinding)
    assert finding.disk.confident and finding.disk.key == key
    assert "a length stands out" in out
    assert "no key length stands out" not in out
    assert "found nothing" not in out
    assert "0 of 2 checks" in out
    assert "nothing to find" not in out
    assert "2 did not come out empty" in out
    assert "did not come out empty: a confident key length; a short period" in out
