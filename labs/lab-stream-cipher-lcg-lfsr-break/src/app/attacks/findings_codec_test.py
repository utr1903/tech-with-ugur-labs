"""Checks for turning Eve's findings into JSON values and back."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.attacks.control_trace import ControlFinding, SolverTrace
from app.attacks.disk_break import DiskFinding, ImageFinding
from app.attacks.findings import read_finding, write_finding
from app.attacks.findings_codec import decode, encode
from app.attacks.wire_break import WireFinding
from app.errors import AttackError
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.logging_setup import Logger


def _finding(key: LcgKey | LfsrKey | None) -> WireFinding:
    """A wire finding with every field set to something recognisable."""
    return WireFinding(
        session="lcg",
        key=key,
        known_bytes=64,
        multipliers=4,
        messages=(b"From: alice\n\x00\xff", b""),
        headers_reproduced=1,
        predicted_offset=2_075,
        predicted=bytes(range(64)),
    )


@pytest.mark.parametrize(
    "key",
    [
        LcgKey(5, 7, 2**32, 11),
        # Taps and state of 127 bits: ints that do not fit 64 bits.
        LfsrKey(127, (1 << 127) | (1 << 64) | 1, (1 << 126) | 3),
        None,
    ],
)
def test_a_wire_finding_round_trips_through_json(
    key: LcgKey | LfsrKey | None, tmp_path: Path, log: Logger
) -> None:
    # Property: encode, write, read and decode give the same finding back.
    finding = _finding(key)
    write_finding("lcg", encode("lcg", finding), tmp_path, log=log)
    assert decode("lcg", read_finding("lcg", tmp_path, log=log)) == finding


def test_bytes_are_stored_as_hex() -> None:
    # Property: the payload holds no bytes objects, only JSON-safe values.
    payload = encode("lcg-secret", _finding(LcgKey(5, 7, 2**32, 11)))
    text = json.dumps(payload)
    assert bytes(range(64)).hex() in text


def test_a_finding_stored_under_the_wrong_target_is_refused() -> None:
    # Property: a wire finding is not a disk finding, and the error says so.
    with pytest.raises(AttackError, match="is not a disk finding"):
        encode("disk", _finding(None))
    disk = DiskFinding(_image("lcg", None), _image("lfsr", None))
    with pytest.raises(AttackError, match="is not a lcg finding"):
        encode("lcg", disk)


def test_a_damaged_payload_names_the_step_to_rerun() -> None:
    # Property: a payload missing a field is a reader line, not a KeyError.
    with pytest.raises(AttackError, match="make break-lcg"):
        decode("lcg", {"session": "lcg"})


def _image(family: str, key: LcgKey | LfsrKey | None) -> ImageFinding:
    """A disk image finding with every field set to something recognisable."""
    return ImageFinding(
        family=family,
        key=key,
        multipliers=0 if key is None else 3,
        archive_sha256="" if key is None else "ab" * 32,
        files=() if key is None else ("notes.txt", "dir/a b.txt"),
        magic_ok=key is not None,
    )


@pytest.mark.parametrize("found", [True, False])
def test_a_disk_finding_round_trips_through_json(
    found: bool, tmp_path: Path, log: Logger
) -> None:
    # Property: both images, with and without a key, survive the file, and
    # writing the same finding again gives the same bytes.
    lcg = LcgKey(5, 7, 2**32 - 5, 11) if found else None
    lfsr = LfsrKey(127, (1 << 127) | (1 << 64) | 1, (1 << 126) | 3) if found else None
    finding = DiskFinding(_image("lcg", lcg), _image("lfsr", lfsr))
    write_finding("disk", encode("disk", finding), tmp_path, log=log)
    first = (tmp_path / "disk.json").read_bytes()
    assert decode("disk", read_finding("disk", tmp_path, log=log)) == finding
    write_finding("disk", encode("disk", finding), tmp_path, log=log)
    assert (tmp_path / "disk.json").read_bytes() == first


def test_a_damaged_disk_payload_names_the_step_to_rerun() -> None:
    # Property: a disk finding missing an image is a reader line.
    with pytest.raises(AttackError, match="make break-disk"):
        decode("disk", {"lcg": {}})


def test_a_control_finding_round_trips_through_json(
    tmp_path: Path, log: Logger
) -> None:
    # Property: both traces survive the file, a missing modulus as null,
    # a 128-bit-sized gcd as an exact integer and the predicted bits as hex.
    wire = SolverTrace(64, 1, None, 258, False, 16, 9, "none", b"\x00\xff")
    disk = SolverTrace(
        512, 2**100 + 7, 3_000_000_001, 4097, True, 8, 8, "lfsr", b"\x5a"
    )
    finding = ControlFinding(wire, disk)
    write_finding("control", encode("control", finding), tmp_path, log=log)
    assert decode("control", read_finding("control", tmp_path, log=log)) == finding


def test_a_damaged_control_finding_is_refused() -> None:
    # Property: a payload without the traces is named damaged, with the step.
    with pytest.raises(AttackError, match="make break-control"):
        decode("control", {"wire": {}})
