"""Checks for sealing and opening the disk images."""

from __future__ import annotations

import json
import re

import pytest

from app.commands.invoke import Invoke
from app.keys.keyjson import key_to_payload
from app.keys.store import load_draw, load_key
from app.keystream.generator import GeneratorKey, keystream
from app.logging_setup import Logger
from app.settings import Settings
from app.vault.archive import pack_folder
from app.vault.images import IMAGE_KEYS, IMAGE_NAMES, file_digests
from app.vault.sectors import apply_keystream

_SEED = 6
_TARGET_IMAGES = {"disk": ("lcg", "lfsr"), "control": ("control",)}


@pytest.mark.parametrize("target", ["disk", "control"])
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
    files = file_digests(settings.sample_dir)
    assert not re.search(r"\bno$", out, re.MULTILINE)
    assert out.count("yes") == len(files) * len(_TARGET_IMAGES[target])
    for digest in files.values():
        assert digest in out


@pytest.mark.parametrize("name", ["lcg", "lfsr", "control"])
def test_image_is_the_archive_under_the_keystream_and_leaks_it_at_the_end(
    settings: Settings, invoke: Invoke, log: Logger, name: str
) -> None:
    # Property: image = archive XOR keystream from offset 0, so the image
    # bytes over the archive's trailing zeros are the keystream there.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "control" if name == "control" else "disk")
    image = (settings.disk_dir / IMAGE_NAMES[name]).read_bytes()
    archive = pack_folder(settings.sample_dir, log=log)
    key = load_key(IMAGE_KEYS[name], settings.keys_dir, log=log)
    assert image != archive
    assert apply_keystream(image, key) == archive
    tail = len(archive) - len(archive.rstrip(b"\0"))
    assert tail >= 16
    stream = keystream(key, 0, len(image))
    assert image[-tail:] == stream[-tail:]


def _secrets(key: GeneratorKey) -> list[str]:
    """Returns str() of every value a key stores, but the family name."""
    # The family name ("lcg") is public and printed on purpose; every
    # number and the control's hex secret is not.
    return [str(v) for k, v in key_to_payload(key).items() if k != "family"]


def _tokens(text: str) -> set[str]:
    """Cuts text into its words and numbers, so a value matches whole."""
    return set(re.findall(r"\w+", text))


@pytest.mark.parametrize("target", ["disk", "control"])
def test_seal_reports_sizes_and_both_previews_but_never_the_key(
    settings: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
    target: str,
) -> None:
    # Property: output names the image, size, sectors and the first and
    # last 16 bytes of each image, and no value of any key it used.
    invoke(settings, "keys", "--seed", str(_SEED))
    capsys.readouterr()
    invoke(settings, "seal", target)
    out = capsys.readouterr().out
    assert "30720 bytes, 60 sectors" in out
    if target == "disk":
        assert "disk-lcg.img" in out and "disk-lfsr.img" in out
        assert "LCG" in out and "LFSR" in out
    for name in _TARGET_IMAGES[target]:
        image = (settings.disk_dir / IMAGE_NAMES[name]).read_bytes()
        assert image[:16].hex() in out and image[-16:].hex() in out
        key = load_key(IMAGE_KEYS[name], settings.keys_dir, log=log)
        assert not _tokens(out) & set(_secrets(key))


def test_sealing_twice_under_one_draw_is_refused_and_changes_nothing(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a second seal prints one line, exits 0, leaves every image
    # byte for byte as it was; new keys allow one seal again.
    invoke(settings, "keys", "--seed", str(_SEED))
    assert invoke(settings, "seal", "disk") == 0
    paths = [settings.disk_dir / IMAGE_NAMES[n] for n in ("lcg", "lfsr")]
    first = [p.read_bytes() for p in paths]
    capsys.readouterr()
    assert invoke(settings, "seal", "disk") == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert "already sealed" in lines[0] and "make keys" in lines[0]
    assert [p.read_bytes() for p in paths] == first
    # Wiping the volumes is part of `make keys`; the new draw differs.
    for path in settings.disk_dir.iterdir():
        path.unlink()
    invoke(settings, "keys", "--seed", str(_SEED))
    capsys.readouterr()
    assert invoke(settings, "seal", "disk") == 0
    assert "already sealed" not in capsys.readouterr().out
    assert [p.read_bytes() for p in paths] != first


def test_a_new_draw_alone_lifts_the_refusal(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the record compares draw counters, so new keys seal again
    # even when the old record is still on the disk volume.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "control")
    invoke(settings, "keys", "--seed", str(_SEED))
    capsys.readouterr()
    assert invoke(settings, "seal", "control") == 0
    assert "already sealed" not in capsys.readouterr().out


def test_the_seal_record_holds_draw_counters_and_no_key_material(
    settings: Settings, invoke: Invoke, log: Logger
) -> None:
    # Property: eve may read the record, so it holds only target -> draw,
    # and no value of any key type, the control's hex secret included.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "disk")
    invoke(settings, "seal", "control")
    record = json.loads((settings.disk_dir / "sealed.json").read_text())
    draw = load_draw(settings.keys_dir, log=log)
    assert record == {"control": draw, "disk": draw}
    tokens = _tokens((settings.disk_dir / "sealed.json").read_text())
    for name in IMAGE_KEYS.values():
        key = load_key(name, settings.keys_dir, log=log)
        assert not tokens & set(_secrets(key))


@pytest.mark.parametrize(
    ("command", "target", "step"),
    [
        ("seal", "disk", "make keys"),
        ("open", "disk", "make keys"),
        ("open", "disk", "make disk"),
        ("open", "control", "make control"),
    ],
)
def test_missing_key_or_image_is_one_reader_line_naming_the_step(
    settings: Settings,
    invoke: Invoke,
    capsys: pytest.CaptureFixture[str],
    command: str,
    target: str,
    step: str,
) -> None:
    # Property: nothing to seal or open gives one line, exit 1, no traceback.
    if step != "make keys":
        invoke(settings, "keys", "--seed", str(_SEED))
    capsys.readouterr()
    assert invoke(settings, command, target) == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and step in lines[0]
    assert "Traceback" not in lines[0]


def test_open_a_damaged_image_exits_1_and_marks_the_files(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a flipped byte in an image is reported, not hidden.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "control")
    path = settings.disk_dir / IMAGE_NAMES["control"]
    data = bytearray(path.read_bytes())
    # Inside the first file's contents, past its 512-byte header.
    data[600] ^= 0xFF
    path.write_bytes(bytes(data))
    capsys.readouterr()
    assert invoke(settings, "open", "control") == 1
    out = capsys.readouterr().out
    assert re.search(r"\bno$", out, re.MULTILINE)
    assert "differ" in out


def test_a_failed_seal_leaves_no_image_when_a_key_is_missing(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: every key is loaded before any image is written, so a
    # missing second key leaves no first image and no record behind.
    invoke(settings, "keys", "--seed", str(_SEED))
    (settings.keys_dir / f"key-{IMAGE_KEYS['lfsr']}.json").unlink()
    capsys.readouterr()
    assert invoke(settings, "seal", "disk") == 1
    assert not (settings.disk_dir / IMAGE_NAMES["lcg"]).exists()
    assert not (settings.disk_dir / "sealed.json").exists()


@pytest.mark.parametrize(
    ("target", "step"), [("disk", "make disk"), ("control", "make control")]
)
def test_open_after_new_keys_names_the_seal_step(
    settings: Settings,
    invoke: Invoke,
    capsys: pytest.CaptureFixture[str],
    target: str,
    step: str,
) -> None:
    # Property: images sealed under an earlier draw are refused with one
    # line naming the seal step, not decrypted into noise.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", target)
    invoke(settings, "keys", "--seed", str(_SEED))
    capsys.readouterr()
    assert invoke(settings, "open", target) == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and "older keys" in lines[0] and step in lines[0]


def test_a_refused_second_seal_still_opens(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the refusal changes nothing, so the images open afterwards.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "disk")
    invoke(settings, "seal", "disk")
    capsys.readouterr()
    assert invoke(settings, "open", "disk") == 0


@pytest.mark.parametrize(
    ("record", "step"),
    [
        ('{"control": "x"}', "make control"),
        ('{"disk": "x"}', "make disk"),
        ("[]", "make control"),
    ],
)
def test_a_damaged_seal_record_names_the_step_that_writes_it(
    settings: Settings,
    invoke: Invoke,
    capsys: pytest.CaptureFixture[str],
    record: str,
    step: str,
) -> None:
    # Property: a bad control entry names `make control`, a bad disk entry
    # `make disk`, and a file that is no record at all the step being run.
    invoke(settings, "keys", "--seed", str(_SEED))
    settings.disk_dir.mkdir(parents=True, exist_ok=True)
    (settings.disk_dir / "sealed.json").write_text(record)
    capsys.readouterr()
    assert invoke(settings, "seal", "control") == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and step in lines[0]
