"""Reading and writing the small JSON files of the key store.

Every record of the key store is a sorted-key JSON object; a file that
is missing or malformed names the `make` step that writes it.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.errors import KeyStoreError


def write_json(path: Path, payload: dict[str, object]) -> None:
    """Writes JSON with sorted keys and a trailing newline."""
    # Sorted keys and a newline make the file diff-friendly and stable.
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")


def write_json_atomic(path: Path, payload: dict[str, object]) -> None:
    """Writes JSON so the file holds either the old or the new content, never half."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # The temporary file sits in the same directory: a rename inside one
    # folder is atomic, a move across folders is not. The name is fixed
    # because one sender at a time is assumed; two at once would need a
    # lock, which this lab does not have.
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    # Path.replace (os.replace) swaps the finished file in: a crash before this line
    # leaves the old offset, a crash after it leaves the new one.
    temporary.replace(path)


def read_json(path: Path, step: str) -> dict[str, object]:
    """Reads a JSON object, naming the step to run if it is wrong."""
    # A missing file means the step that writes it has not run yet.
    if not path.is_file():
        raise KeyStoreError(f"{path.name} not found, run `make {step}` first")
    try:
        payload = json.loads(path.read_text())
    except json.JSONDecodeError as err:
        raise KeyStoreError(
            f"{path.name} is not valid JSON ({err}); run `make {step}` again"
        ) from err
    if not isinstance(payload, dict):
        raise KeyStoreError(
            f"{path.name} must hold a JSON object; run `make {step}` again"
        )
    return payload


def int_field(payload: dict[str, object], name: str, file: str, step: str) -> int:
    """Returns payload[name] as an int (never a bool), or raises KeyStoreError."""
    value = payload.get(name)
    if not isinstance(value, int) or isinstance(value, bool):
        raise KeyStoreError(
            f"{file}: `{name}` must be an integer; run `make {step}` again"
        )
    return value
