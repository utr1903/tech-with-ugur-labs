"""Checks for turning Eve's findings into JSON values and back."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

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


def test_a_damaged_payload_names_the_step_to_rerun() -> None:
    # Property: a payload missing a field is a reader line, not a KeyError.
    with pytest.raises(AttackError, match="make break-lcg"):
        decode("lcg", {"session": "lcg"})
