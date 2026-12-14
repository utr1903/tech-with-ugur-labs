"""Steps 1 to 3 and 6 of the lecture: the messages alice encrypts.

A message is the public header followed by a body cut from a book, so
the bodies are real English. A generator seeded from an explicit label
keeps every run repeatable.
"""

from __future__ import annotations

import random
from pathlib import Path

from app.errors import KeyStoreError
from app.net.format import build_message
from app.net.sessions import SESSIONS
from app.tuning import MESSAGE_COUNT, MESSAGE_LONGEST, MESSAGE_SHORTEST

__all__ = ["SESSIONS", "read_source", "select_messages"]


def read_source(path: Path) -> bytes:
    """Reads the book the bodies are cut from, whitespace runs collapsed."""
    try:
        text = path.read_text(encoding="utf-8")
    # A missing file and a file that is not UTF-8 text are equally unusable.
    except (OSError, UnicodeDecodeError) as err:
        raise KeyStoreError(f"cannot read the messages at {path}") from err
    # str.split() with no argument splits on every whitespace run, so
    # joining with one space collapses runs and strips both ends.
    return " ".join(text.split()).encode("utf-8")


def _cut(text: bytes, rng: random.Random) -> tuple[bytes, ...]:
    """Cuts MESSAGE_COUNT non-overlapping windows of varying length."""
    lengths = [
        rng.randint(MESSAGE_SHORTEST, MESSAGE_LONGEST) for _ in range(MESSAGE_COUNT)
    ]
    # The windows must fit side by side; what is left over is the slack
    # the random gaps are drawn from.
    slack = len(text) - sum(lengths)
    if slack < 0:
        raise KeyStoreError(
            f"cannot cut {MESSAGE_COUNT} messages from a source of {len(text)} bytes"
        )
    # Sorted gaps keep the windows in order and never overlapping:
    # start_i = gap_i + (length_0 + ... + length_{i-1}).
    gaps = sorted(rng.randint(0, slack) for _ in range(MESSAGE_COUNT))
    windows: list[bytes] = []
    start = 0
    for gap, length in zip(gaps, lengths, strict=True):
        windows.append(text[gap + start : gap + start + length])
        start += length
    return tuple(windows)


def select_messages(source: bytes, *, seed: int, session: str) -> tuple[bytes, ...]:
    """Returns the session's whole messages (header and body), the same per seed."""
    # Each session has its own generator, so changing one session's
    # messages never changes another's.
    bodies = _cut(source, random.Random(f"{seed}:{session}:0"))
    return tuple(build_message(body) for body in bodies)
