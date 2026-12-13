"""Checks for sealing and opening the disk images."""

from __future__ import annotations

import json
import re

import pytest

from app.commands.invoke import Invoke
from app.keys.keyjson import key_to_payload
from app.keys.store import load_draw, load_key
from app.keystream.generator import keystream
from app.logging_setup import Logger
from app.settings import Settings
from app.vault.archive import pack_folder, zero_tail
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
    # Property: image = archive XOR keystream from offset 0, so the last
    # zero_tail(archive) image bytes are the keystream at those offsets.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "control" if name == "control" else "disk")
    image = (settings.disk_dir / IMAGE_NAMES[name]).read_bytes()
    archive = pack_folder(settings.sample_dir, log=log)
    key = load_key(IMAGE_KEYS[name], settings.keys_dir, log=log)
    assert image != archive
    assert apply_keystream(image, key) == archive
    tail = zero_tail(archive)
    assert tail >= 16
    stream = keystream(key, 0, len(image))
    assert image[-tail:] == stream[-tail:]


def test_seal_reports_sizes_and_both_previews_but_never_the_key(
    settings: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: output names family, size, sectors, image and the first and
    # last 16 bytes of each image, and none of a key's numbers.
    invoke(settings, "keys", "--seed", str(_SEED))
    capsys.readouterr()
    invoke(settings, "seal", "disk")
    out = capsys.readouterr().out
    assert "disk-lcg.img" in out and "disk-lfsr.img" in out
    assert "30720 bytes, 60 sectors" in out
    assert "LCG" in out and "LFSR" in out
    for name in ("lcg", "lfsr"):
        image = (settings.disk_dir / IMAGE_NAMES[name]).read_bytes()
        assert image[:16].hex() in out and image[-16:].hex() in out
        key = load_key(IMAGE_KEYS[name], settings.keys_dir, log=log)
        for value in key_to_payload(key).values():
            if isinstance(value, int) and value > 10**6 and value != 2**32:
                assert str(value) not in out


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
    # Property: eve may read the record, so it holds only target -> draw.
    invoke(settings, "keys", "--seed", str(_SEED))
    invoke(settings, "seal", "disk")
    invoke(settings, "seal", "control")
    record = json.loads((settings.disk_dir / "sealed.json").read_text())
    draw = load_draw(settings.keys_dir, log=log)
    assert record == {"control": draw, "disk": draw}
    text = json.dumps(record)
    for name in IMAGE_KEYS.values():
        key = load_key(name, settings.keys_dir, log=log)
        for value in key_to_payload(key).values():
            if isinstance(value, int) and value > draw:
                assert str(value) not in text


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
