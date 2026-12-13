"""Steps 1 and 3 of the lecture: the messages alice encrypts.

The plaintexts are windows cut from a book, so they are real English.
A generator seeded from an explicit label keeps every run repeatable.
Under `restart` the pair of messages dragged in step 3 must hold a
known phrase in exactly one of them, so that session is redrawn until
a pair does.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path

from app.errors import KeyStoreError
from app.stats.prose import to_prose
from app.tuning import CRIBS, MESSAGE_COUNT, MESSAGE_LONGEST, MESSAGE_SHORTEST

# The session whose first two messages must carry a usable crib.
_RESTART = "restart"
# A seed that needs more redraws than this has a source that cannot work.
_MAX_ATTEMPTS = 1000

# The wire sessions of the lecture, in order.
SESSIONS = ("otp", "restart")


@dataclass(frozen=True)
class CribTruth:
    """Where a known phrase really sits: its bytes, offset and message."""

    crib: bytes
    offset: int
    holder: int


def read_source(path: Path) -> bytes:
    """Reads the book the messages are cut from, whitespace collapsed."""
    try:
        return to_prose(path.read_text(encoding="utf-8"))
    # A missing file and a file that is not UTF-8 text are equally unusable.
    except (OSError, UnicodeDecodeError) as err:
        raise KeyStoreError(f"cannot read the messages at {path}") from err


def crib_truth(first: bytes, second: bytes) -> CribTruth | None:
    """Finds the first crib that occurs once in one message and not in the other."""
    # A crib dragged over the longer message past the shorter one's end
    # has no partner byte to reveal, so it must lie inside min(len).
    common = min(len(first), len(second))
    for crib in CRIBS:
        counts = (first.count(crib), second.count(crib))
        # Exactly one message holds it, exactly once: the drag has one answer.
        if sorted(counts) != [0, 1]:
            continue
        holder = counts.index(1)
        offset = (first, second)[holder].find(crib)
        if offset + len(crib) <= common:
            return CribTruth(crib=crib, offset=offset, holder=holder)
    return None


def _cut(text: bytes, rng: random.Random) -> tuple[bytes, ...]:
    """Cuts MESSAGE_COUNT non-overlapping windows of varying length."""
    # Lengths vary, so late columns are covered by fewer messages.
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
    """Cuts the session's messages from `source`, the same for one seed."""
    # Each session has its own generator, so changing one session's
    # messages never changes another's.
    for attempt in range(_MAX_ATTEMPTS):
        messages = _cut(source, random.Random(f"{seed}:{session}:{attempt}"))
        # Only the restart session needs a crib; others take attempt 0.
        if session != _RESTART or crib_truth(messages[0], messages[1]) is not None:
            return messages
    raise KeyStoreError(
        f"no pair of messages holds a known phrase in {_MAX_ATTEMPTS} tries"
    )
