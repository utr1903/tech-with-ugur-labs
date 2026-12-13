"""Steps 1 to 3 and 6 of the lecture: everything the wire carried, for Eve.

The wire writes one line per message it forwards and the attack steps
read them back. Only the keystream offset and the ciphertext are recorded,
the two things anyone tapping the wire sees.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.errors import FrameError


@dataclass(frozen=True)
class Captured:
    """One message as it crossed the wire: its keystream offset and ciphertext."""

    offset: int
    ciphertext: bytes


def _path(directory: Path, session: str) -> Path:
    """Returns the capture file of one session."""
    return directory / f"{session}.jsonl"


def start_capture(directory: Path, session: str) -> None:
    """Empties the capture of `session`, so a new session replaces the old."""
    # The attacker must see one session, not a mix of several.
    path = _path(directory, session)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("")


def append_capture(directory: Path, session: str, frame: Captured) -> None:
    """Appends one captured message as a JSON line."""
    # Hex keeps NUL and newline bytes from breaking the one-line-per-
    # message layout; one object per line keeps the file append-only.
    line = json.dumps(
        {"offset": frame.offset, "ciphertext": frame.ciphertext.hex()}, sort_keys=True
    )
    with _path(directory, session).open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def _parse_line(line: str) -> Captured:
    """Decodes one capture line, raising ValueError, KeyError or TypeError."""
    decoded = json.loads(line)
    offset = decoded["offset"]
    # bool is an int subclass in Python, but is not an offset.
    if not isinstance(offset, int) or isinstance(offset, bool):
        raise TypeError("the offset is not an integer")
    return Captured(offset, bytes.fromhex(decoded["ciphertext"]))


def read_capture(directory: Path, session: str) -> tuple[Captured, ...]:
    """Returns the captured messages of `session`, in the order sent."""
    path = _path(directory, session)
    step = f"run `make {session}` first"
    # No file means the send step never ran.
    if not path.is_file():
        raise FrameError(f"no captured {session} traffic, {step}")
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line]
    # A truncated-but-empty file is just as useless to an attack.
    if not lines:
        raise FrameError(f"the {session} capture is empty, {step}")
    try:
        return tuple(_parse_line(line) for line in lines)
    # json.JSONDecodeError and a bad hex digit are both ValueErrors.
    except (ValueError, KeyError, TypeError) as err:
        raise FrameError(f"the {session} capture is damaged, {step}") from err
