"""What Eve found, as plain values, and how each kind becomes JSON.

Lecture: every break command of steps 3 to 6 leaves a finding. This
module owns the shapes and the conversion to and from JSON-safe
values; `findings.py` owns the files. Bytes are stored as hex strings
and a finding holds no timings, so the same traffic always gives the
same file.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from app.attacks.cribdrag import Placement
from app.attacks.snapshot_diff import SnapshotFinding
from app.errors import AttackError


@dataclass(frozen=True)
class CribFinding:
    """Each listed phrase's best placement, the most English-looking first."""

    placements: tuple[Placement, ...]


@dataclass(frozen=True)
class ColumnFinding:
    """The plaintexts the column solve recovered, in the order sent."""

    plaintexts: tuple[bytes, ...]


@dataclass(frozen=True)
class DiskFinding:
    """The key length and the key, from the statistics and from the padding."""

    length: int
    confident: bool
    key: bytes
    # None when the last sector shows no short period.
    padding_key: bytes | None


@dataclass(frozen=True)
class ControlFinding:
    """Every attack against the pad used properly, and the decoy key."""

    crib: CribFinding
    columns: ColumnFinding
    disk: DiskFinding
    decoy: bytes
    decoy_key: bytes


# The union of every finding; later steps add theirs here.
type Finding = (
    CribFinding | ColumnFinding | SnapshotFinding | DiskFinding | ControlFinding
)


def _encode_placement(p: Placement) -> dict[str, Any]:
    """Turns a placement into JSON-safe values."""
    # JSON has no infinity, so "not text" is stored as null.
    score = None if math.isinf(p.score) else p.score
    return {
        "crib": p.crib.hex(),
        "offset": p.offset,
        "revealed": p.revealed.hex(),
        "score": score,
    }


def _decode_placement(raw: dict[str, Any]) -> Placement:
    """Rebuilds a placement from `_encode_placement`'s output."""
    score = -math.inf if raw["score"] is None else float(raw["score"])
    return Placement(
        bytes.fromhex(raw["crib"]),
        int(raw["offset"]),
        bytes.fromhex(raw["revealed"]),
        score,
    )


def _encode_crib(f: CribFinding) -> dict[str, Any]:
    """Turns the placements of a crib drag into JSON-safe values."""
    return {"placements": [_encode_placement(p) for p in f.placements]}


def _decode_crib(raw: dict[str, Any]) -> CribFinding:
    """Rebuilds a crib finding from `_encode_crib`'s output."""
    return CribFinding(tuple(_decode_placement(p) for p in raw["placements"]))


def _encode_columns(f: ColumnFinding) -> dict[str, Any]:
    """Turns the recovered plaintexts into hex strings."""
    return {"plaintexts": [m.hex() for m in f.plaintexts]}


def _decode_columns(raw: dict[str, Any]) -> ColumnFinding:
    """Rebuilds a column finding from `_encode_columns`'s output."""
    return ColumnFinding(tuple(bytes.fromhex(m) for m in raw["plaintexts"]))


def _encode_snapshot(f: SnapshotFinding) -> dict[str, Any]:
    """Turns the added file into JSON-safe values."""
    return {
        "changed_sectors": list(f.changed_sectors),
        "content": f.content.hex(),
        "name": f.name,
    }


def _decode_snapshot(raw: dict[str, Any]) -> SnapshotFinding:
    """Rebuilds a snapshot finding from `_encode_snapshot`'s output."""
    return SnapshotFinding(
        tuple(int(n) for n in raw["changed_sectors"]),
        str(raw["name"]),
        bytes.fromhex(raw["content"]),
    )


def _encode_disk(f: DiskFinding) -> dict[str, Any]:
    """Turns the two key guesses into JSON-safe values."""
    padding = None if f.padding_key is None else f.padding_key.hex()
    return {
        "confident": f.confident,
        "key": f.key.hex(),
        "length": f.length,
        "padding_key": padding,
    }


def _decode_disk(raw: dict[str, Any]) -> DiskFinding:
    """Rebuilds a disk finding from `_encode_disk`'s output."""
    padding = raw["padding_key"]
    return DiskFinding(
        int(raw["length"]),
        bool(raw["confident"]),
        bytes.fromhex(raw["key"]),
        None if padding is None else bytes.fromhex(padding),
    )


def _encode_control(f: ControlFinding) -> dict[str, Any]:
    """Nests the three attacks' encodings beside the decoy and its key."""
    return {
        "columns": _encode_columns(f.columns),
        "crib": _encode_crib(f.crib),
        "decoy": f.decoy.hex(),
        "decoy_key": f.decoy_key.hex(),
        "disk": _encode_disk(f.disk),
    }


def _decode_control(raw: dict[str, Any]) -> ControlFinding:
    """Rebuilds a control finding from `_encode_control`'s output."""
    return ControlFinding(
        _decode_crib(raw["crib"]),
        _decode_columns(raw["columns"]),
        _decode_disk(raw["disk"]),
        bytes.fromhex(raw["decoy"]),
        bytes.fromhex(raw["decoy_key"]),
    )


def encode(target: str, finding: Finding) -> dict[str, Any]:
    """Turns a finding into JSON-safe values, checking it fits its target."""
    # Each target stores one kind; a mismatch is a bug worth a plain error.
    if target == "cribdrag" and isinstance(finding, CribFinding):
        return _encode_crib(finding)
    if target == "restart" and isinstance(finding, ColumnFinding):
        return _encode_columns(finding)
    if target == "snapshot" and isinstance(finding, SnapshotFinding):
        return _encode_snapshot(finding)
    if target == "disk" and isinstance(finding, DiskFinding):
        return _encode_disk(finding)
    if target == "otp" and isinstance(finding, ControlFinding):
        return _encode_control(finding)
    raise AttackError(f"a {type(finding).__name__} is not a {target} finding")


def decode(target: str, payload: dict[str, Any]) -> Finding:
    """Rebuilds the finding of `target` from `encode`'s output."""
    if target == "cribdrag":
        return _decode_crib(payload)
    if target == "restart":
        return _decode_columns(payload)
    if target == "snapshot":
        return _decode_snapshot(payload)
    if target == "disk":
        return _decode_disk(payload)
    if target == "otp":
        return _decode_control(payload)
    raise AttackError(f"no {target} finding is stored yet")
