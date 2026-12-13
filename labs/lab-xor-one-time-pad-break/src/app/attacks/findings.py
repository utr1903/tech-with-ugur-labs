"""What Eve found on the wire and on the disk, stored as JSON.

Lecture: every break command of steps 3 to 5 writes one, and the
checks compare it with the truth. Bytes are stored as hex strings and
a finding holds no timings, so the same traffic always gives the same
file.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.attacks.cribdrag import Placement
from app.attacks.snapshot_diff import SnapshotFinding
from app.errors import AttackError
from app.logging_setup import Logger

# Every break leaves one finding under one of these names.
TARGETS = ("otp", "cribdrag", "restart", "snapshot", "disk")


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


# The union of every finding; later steps add theirs here.
type Finding = CribFinding | ColumnFinding | SnapshotFinding | DiskFinding


def _path(target: str, directory: Path) -> Path:
    """Returns the file of one target, refusing names outside TARGETS."""
    # The target becomes a file name, so only known names are allowed.
    if target not in TARGETS:
        raise AttackError(f"unknown target {target!r}, use one of {TARGETS}")
    return directory / f"{target}.json"


def _step(target: str) -> str:
    """Names the make step that leaves the finding of `target`."""
    return f"`make break-{target}`"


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


def _encode(target: str, finding: Finding) -> dict[str, Any]:
    """Turns a finding into JSON-safe values, checking it fits its target."""
    # Each target stores one kind; a mismatch is a bug worth a plain error.
    if target == "cribdrag" and isinstance(finding, CribFinding):
        return {"placements": [_encode_placement(p) for p in finding.placements]}
    if target == "restart" and isinstance(finding, ColumnFinding):
        return {"plaintexts": [m.hex() for m in finding.plaintexts]}
    if target == "snapshot" and isinstance(finding, SnapshotFinding):
        return {
            "changed_sectors": list(finding.changed_sectors),
            "content": finding.content.hex(),
            "name": finding.name,
        }
    if target == "disk" and isinstance(finding, DiskFinding):
        padding = None if finding.padding_key is None else finding.padding_key.hex()
        return {
            "confident": finding.confident,
            "key": finding.key.hex(),
            "length": finding.length,
            "padding_key": padding,
        }
    raise AttackError(f"a {type(finding).__name__} is not a {target} finding")


def _decode(target: str, payload: dict[str, Any]) -> Finding:
    """Rebuilds the finding of `target` from `_encode`'s output."""
    if target == "cribdrag":
        return CribFinding(tuple(_decode_placement(p) for p in payload["placements"]))
    if target == "restart":
        return ColumnFinding(tuple(bytes.fromhex(m) for m in payload["plaintexts"]))
    if target == "snapshot":
        return SnapshotFinding(
            tuple(int(n) for n in payload["changed_sectors"]),
            str(payload["name"]),
            bytes.fromhex(payload["content"]),
        )
    if target == "disk":
        padding = payload["padding_key"]
        return DiskFinding(
            int(payload["length"]),
            bool(payload["confident"]),
            bytes.fromhex(payload["key"]),
            None if padding is None else bytes.fromhex(padding),
        )
    raise AttackError(f"no {target} finding is stored yet")


def _store(path: Path, text: str) -> None:
    """Writes `text` to `path` in one step, turning a file error into `AttackError`."""
    # Write beside the target, then rename: a reader never sees half a file.
    temporary = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(path)
    except OSError as err:
        raise AttackError(
            f"cannot write {path.name} in {path.parent}: {err.strerror}"
        ) from err


def write_finding(
    target: str, finding: Finding, directory: Path, *, log: Logger
) -> None:
    """Writes `finding` to `<target>.json` in `directory`."""
    path = _path(target, directory)
    try:
        log.info("Saving finding...", path=str(path))
        payload = _encode(target, finding)
        # Sorted keys and a newline keep the file stable between runs.
        _store(path, json.dumps(payload, sort_keys=True, indent=2) + "\n")
    except Exception:
        log.exception("Saving finding failed.", path=str(path))
        raise
    else:
        log.info("Saving finding succeeded.", path=str(path))


def _parse(target: str, path: Path) -> Finding:
    """Reads and decodes one finding file, or raises `AttackError`."""
    try:
        return _decode(target, json.loads(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError) as err:
        raise AttackError(
            f"cannot read the {target} finding, run {_step(target)} again"
        ) from err
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as err:
        raise AttackError(
            f"the {target} finding is damaged, run {_step(target)} first"
        ) from err


def read_finding(target: str, directory: Path, *, log: Logger) -> Finding:
    """Reads `<target>.json` from `directory`."""
    path = _path(target, directory)
    # No file means the break has not run yet.
    if not path.is_file():
        raise AttackError(f"no {target} finding, run {_step(target)} first")
    try:
        log.info("Loading finding...", path=str(path))
        finding = _parse(target, path)
    except Exception:
        log.exception("Loading finding failed.", path=str(path))
        raise
    else:
        log.info("Loading finding succeeded.", path=str(path))
        return finding
