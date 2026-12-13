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
