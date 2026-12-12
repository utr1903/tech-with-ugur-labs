"""The capture of the cast table: everything the wire carried, for Eve.

The wire writes one line per ciphertext it forwards and the attack
steps read them back; nothing but ciphertext is ever recorded.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.errors import AttackError


def _path(directory: Path, cipher: str) -> Path:
    """Returns the capture file of one cipher."""
    return directory / f"{cipher}.jsonl"


def start_capture(directory: Path, cipher: str) -> None:
    """Empties the capture of `cipher`, so a new session replaces the old."""
    # The attacker must see one session, not a mix of several.
    path = _path(directory, cipher)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("")


def append_capture(directory: Path, cipher: str, ciphertext: str) -> None:
    """Appends one captured ciphertext as a JSON line."""
    # One object per line keeps the file append-only and easy to read.
    with _path(directory, cipher).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"ciphertext": ciphertext}) + "\n")


def read_capture(directory: Path, cipher: str) -> tuple[str, ...]:
    """Returns the captured ciphertexts of `cipher`, in the order sent."""
    path = _path(directory, cipher)
    step = f"run `make {cipher}` first"
    # No file means the send step never ran.
    if not path.is_file():
        raise AttackError(f"no captured {cipher} traffic, {step}")
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line]
    # A truncated-but-empty file is just as useless to an attack.
    if not lines:
        raise AttackError(f"the {cipher} capture is empty, {step}")
    try:
        return tuple(str(json.loads(line)["ciphertext"]) for line in lines)
    except (json.JSONDecodeError, KeyError, TypeError) as err:
        raise AttackError(f"the {cipher} capture is damaged, {step}") from err
