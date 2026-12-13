"""What Eve found, stored as JSON files in the findings folder.

Lecture: every break command writes one, and the checks compare it
with the truth. The shapes and their JSON live in `findings_codec`;
this module names the files and writes them in one step.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.attacks.findings_codec import (
    ColumnFinding,
    ControlFinding,
    CribFinding,
    DiskFinding,
    Finding,
    decode,
    encode,
)
from app.attacks.snapshot_diff import SnapshotFinding
from app.errors import AttackError
from app.logging_setup import Logger

# The kinds are defined in `findings_codec`; callers import them from here.
__all__ = [
    "TARGETS",
    "ColumnFinding",
    "ControlFinding",
    "CribFinding",
    "DiskFinding",
    "Finding",
    "SnapshotFinding",
    "read_finding",
    "write_finding",
]

# Every break leaves one finding under one of these names.
TARGETS = ("otp", "cribdrag", "restart", "snapshot", "disk")


def _path(target: str, directory: Path) -> Path:
    """Returns the file of one target, refusing names outside TARGETS."""
    # The target becomes a file name, so only known names are allowed.
    if target not in TARGETS:
        raise AttackError(f"unknown target {target!r}, use one of {TARGETS}")
    return directory / f"{target}.json"


def _step(target: str) -> str:
    """Names the make step that leaves the finding of `target`."""
    return f"`make break-{target}`"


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
        payload = encode(target, finding)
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
        return decode(target, json.loads(path.read_text(encoding="utf-8")))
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
