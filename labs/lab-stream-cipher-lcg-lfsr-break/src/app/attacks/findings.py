"""What Eve found, stored as JSON files in the findings folder.

Lecture: every break command writes one, and the checks compare it
with the truth. This module names the files and writes them in one
step; each file holds one JSON object with sorted keys and no timings,
so the same traffic always gives the same file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.errors import AttackError
from app.logging_setup import Logger

# The three wire breaks, whose findings are all of one kind.
WIRE_TARGETS: tuple[str, ...] = ("lcg", "lcg-secret", "lfsr")

# Every break leaves one finding under one of these names: the three wire
# breaks, the disk break and the control.
TARGETS: tuple[str, ...] = (*WIRE_TARGETS, "disk", "control")

# A finding as JSON-safe values: bytes are stored as hex strings.
type Payload = dict[str, Any]


def finding_path(target: str, directory: Path) -> Path:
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
    target: str, payload: Payload, directory: Path, *, log: Logger
) -> None:
    """Writes `payload` to `<target>.json` in `directory`."""
    path = finding_path(target, directory)
    try:
        log.info("Saving finding...", path=str(path))
        # Sorted keys and a newline keep the file stable between runs.
        _store(path, json.dumps(payload, sort_keys=True, indent=2) + "\n")
    except Exception:
        log.exception("Saving finding failed.", path=str(path))
        raise
    else:
        log.info("Saving finding succeeded.", path=str(path))


def _parse(target: str, path: Path) -> Payload:
    """Reads one finding file as a JSON object, or raises `AttackError`."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as err:
        raise AttackError(
            f"cannot read the {target} finding, run {_step(target)} again"
        ) from err
    except json.JSONDecodeError as err:
        raise AttackError(
            f"the {target} finding is damaged, run {_step(target)} first"
        ) from err
    # Every finding is an object; anything else was not written here.
    if not isinstance(payload, dict):
        raise AttackError(f"the {target} finding is damaged, run {_step(target)} first")
    return payload


def read_finding(target: str, directory: Path, *, log: Logger) -> Payload:
    """Reads `<target>.json` from `directory`."""
    path = finding_path(target, directory)
    # No file means the break has not run yet.
    if not path.is_file():
        raise AttackError(f"no {target} finding, run {_step(target)} first")
    try:
        log.info("Loading finding...", path=str(path))
        payload = _parse(target, path)
    except Exception:
        log.exception("Loading finding failed.", path=str(path))
        raise
    else:
        log.info("Loading finding succeeded.", path=str(path))
        return payload
