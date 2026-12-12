"""Saving and loading the keys and the messages the sender sent.

The sender writes `keys.json` and `sent-<cipher>.json`; the receiver
and the checks read them. Eve never sees this folder.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from app.errors import KeyStoreError
from app.keys.generate import KeySet
from app.logging_setup import Logger

_KEYS_FILE = "keys.json"


@dataclass(frozen=True)
class Sent:
    """What the sender transmitted under one cipher: messages and key."""

    cipher: str
    messages: tuple[str, ...]
    key: tuple[int, ...]


def _write(path: Path, payload: dict[str, object]) -> None:
    """Writes JSON with sorted keys and a trailing newline."""
    # Sorted keys and a newline make the file diff-friendly and stable.
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")


def _rerun(step: str) -> str:
    """Names the step that writes the file, for every error message."""
    return f"run `make {step}` again"


def _read(path: Path, step: str) -> dict[str, object]:
    """Reads a JSON object, naming the step to run if it is missing."""
    # A missing file means the step that writes it has not run yet.
    if not path.is_file():
        raise KeyStoreError(f"{path.name} not found, run `make {step}` first")
    try:
        payload = json.loads(path.read_text())
    except json.JSONDecodeError as err:
        raise KeyStoreError(
            f"{path.name} is not valid JSON ({err}); {_rerun(step)}"
        ) from err
    if not isinstance(payload, dict):
        raise KeyStoreError(f"{path.name} must hold a JSON object; {_rerun(step)}")
    return payload


def _ints(
    payload: dict[str, object], name: str, file: str, step: str
) -> tuple[int, ...]:
    """Returns payload[name] as a tuple of ints, or raises KeyStoreError."""
    value = payload.get(name)
    if not isinstance(value, list) or not all(
        isinstance(v, int) and not isinstance(v, bool) for v in value
    ):
        raise KeyStoreError(
            f"{file}: `{name}` must be a list of integers; {_rerun(step)}"
        )
    return tuple(value)


def _int(payload: dict[str, object], name: str, file: str, step: str) -> int:
    """Returns payload[name] as an int, or raises KeyStoreError."""
    value = payload.get(name)
    if not isinstance(value, int) or isinstance(value, bool):
        raise KeyStoreError(f"{file}: `{name}` must be an integer; {_rerun(step)}")
    return value


def _parse_sent(payload: dict[str, object], cipher: str, file: str) -> Sent:
    """Validates a sent-record payload and builds the `Sent`."""
    messages = payload.get("messages")
    # The file must describe the cipher it is named after, and hold text.
    if payload.get("cipher") != cipher or not isinstance(messages, list):
        raise KeyStoreError(f"{file} does not hold {cipher} messages; {_rerun(cipher)}")
    if not all(isinstance(m, str) for m in messages):
        raise KeyStoreError(
            f"{file}: `messages` must be a list of text; {_rerun(cipher)}"
        )
    return Sent(cipher, tuple(messages), _ints(payload, "key", file, cipher))


def save_keys(keys: KeySet, directory: Path, *, log: Logger) -> None:
    """Writes the key set to `keys.json` in `directory`."""
    path = directory / _KEYS_FILE
    try:
        log.info("Saving keys...", path=str(path))
        _write(
            path,
            {
                "seed": keys.seed,
                "shift": keys.shift,
                "substitution": list(keys.substitution),
                "vigenere": list(keys.vigenere),
                "disk_shift": keys.disk_shift,
                "disk_vigenere": list(keys.disk_vigenere),
            },
        )
    except Exception:
        log.exception("Saving keys failed.", path=str(path))
        raise
    else:
        log.info("Saving keys succeeded.", path=str(path))


def load_keys(directory: Path, *, log: Logger) -> KeySet:
    """Reads and validates `keys.json` from `directory`."""
    path = directory / _KEYS_FILE
    try:
        log.info("Loading keys...", path=str(path))
        payload = _read(path, "keys")
        keys = KeySet(
            seed=_int(payload, "seed", path.name, "keys"),
            shift=_int(payload, "shift", path.name, "keys"),
            substitution=_ints(payload, "substitution", path.name, "keys"),
            vigenere=_ints(payload, "vigenere", path.name, "keys"),
            disk_shift=_int(payload, "disk_shift", path.name, "keys"),
            disk_vigenere=_ints(payload, "disk_vigenere", path.name, "keys"),
        )
    except Exception:
        log.exception("Loading keys failed.", path=str(path))
        raise
    else:
        log.info("Loading keys succeeded.", path=str(path))
        return keys


def save_sent(
    cipher: str,
    messages: Sequence[str],
    key: Sequence[int],
    directory: Path,
    *,
    log: Logger,
) -> None:
    """Writes what the sender transmitted under `cipher`."""
    path = directory / f"sent-{cipher}.json"
    try:
        log.info("Saving sent messages...", path=str(path), messages=len(messages))
        _write(path, {"cipher": cipher, "messages": list(messages), "key": list(key)})
    except Exception:
        log.exception("Saving sent messages failed.", path=str(path))
        raise
    else:
        log.info("Saving sent messages succeeded.", path=str(path))


def load_sent(cipher: str, directory: Path, *, log: Logger) -> Sent:
    """Reads and validates `sent-<cipher>.json` from `directory`."""
    path = directory / f"sent-{cipher}.json"
    try:
        log.info("Loading sent messages...", path=str(path))
        sent = _parse_sent(_read(path, cipher), cipher, path.name)
    except Exception:
        log.exception("Loading sent messages failed.", path=str(path))
        raise
    else:
        log.info("Loading sent messages succeeded.", path=str(path))
        return sent


def forget_sent(directory: Path, *, log: Logger) -> int:
    """Deletes every sent record in `directory`; returns how many went."""
    try:
        log.info("Forgetting sent records...", directory=str(directory))
        # Records made under older keys would never match the new keys.
        stale = sorted(directory.glob("sent-*.json"))
        for path in stale:
            path.unlink()
    except Exception:
        log.exception("Forgetting sent records failed.", directory=str(directory))
        raise
    else:
        log.info("Forgetting sent records succeeded.", removed=len(stale))
        return len(stale)
