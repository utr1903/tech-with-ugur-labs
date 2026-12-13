"""What Eve found: the recovered key and plaintext of each break.

Lecture: every break command of steps 1 to 5 writes one, and
`make verify` compares it with the truth. A finding holds no timings, so the same
traffic always yields the same file.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.errors import AttackError
from app.logging_setup import Logger

# Every break leaves one finding under one of these names.
TARGETS = (
    "caesar",
    "substitution",
    "vigenere",
    "control",
    "disk-shift",
    "disk-vigenere",
)


@dataclass(frozen=True)
class Finding:
    """One recovered key, the plaintexts it gives and Eve's confidence.

    For a disk target `plaintexts` is empty and `confident` carries the
    result of the `ustar` check.
    """

    target: str
    key: tuple[int, ...]
    plaintexts: tuple[str, ...]
    confident: bool


def _path(target: str, directory: Path) -> Path:
    """Returns the file of one target, refusing names outside TARGETS."""
    # The target becomes a file name, so only known names are allowed.
    if target not in TARGETS:
        raise AttackError(f"unknown target {target!r}, use one of {TARGETS}")
    return directory / f"{target}.json"


def _store(path: Path, text: str) -> None:
    """Writes `text` to `path`, turning a file error into `AttackError`."""
    # A full or read-only findings folder should read as a lab failure
    # the reader can act on, not as a raw operating-system error.
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except OSError as err:
        raise AttackError(
            f"cannot write {path.name} in {path.parent}: {err.strerror}"
        ) from err


def _load(path: Path, target: str) -> str:
    """Reads a finding file, turning a file error into `AttackError`."""
    # An unreadable or non-text file is as unusable as a damaged one.
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise AttackError(
            f"cannot read the {target} finding, run "
            f"`make break-{target.split('-')[0]}` again"
        ) from err


def write_finding(finding: Finding, directory: Path, *, log: Logger) -> None:
    """Writes `finding` to `<target>.json` in `directory`."""
    path = _path(finding.target, directory)
    try:
        log.info("Saving finding...", path=str(path))
        payload = {
            "target": finding.target,
            "key": list(finding.key),
            "plaintexts": list(finding.plaintexts),
            "confident": finding.confident,
        }
        # Sorted keys and a newline keep the file stable between runs.
        _store(path, json.dumps(payload, sort_keys=True, indent=2) + "\n")
    except Exception:
        log.exception("Saving finding failed.", path=str(path))
        raise
    else:
        log.info("Saving finding succeeded.", path=str(path))


def _parse(target: str, text: str) -> Finding:
    """Builds a `Finding` from JSON text, or raises `AttackError`."""
    step = f"run `make break-{target.split('-')[0]}` first"
    try:
        payload = json.loads(text)
        return Finding(
            target=str(payload["target"]),
            key=tuple(int(k) for k in payload["key"]),
            plaintexts=tuple(str(p) for p in payload["plaintexts"]),
            confident=bool(payload["confident"]),
        )
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as err:
        raise AttackError(f"the {target} finding is damaged, {step}") from err


def read_finding(target: str, directory: Path, *, log: Logger) -> Finding:
    """Reads `<target>.json` from `directory`."""
    path = _path(target, directory)
    # No file means the break has not run yet.
    if not path.is_file():
        raise AttackError(
            f"no {target} finding, run `make break-{target.split('-')[0]}` first"
        )
    try:
        log.info("Loading finding...", path=str(path))
        finding = _parse(target, _load(path, target))
    except Exception:
        log.exception("Loading finding failed.", path=str(path))
        raise
    else:
        log.info("Loading finding succeeded.", path=str(path))
        return finding
