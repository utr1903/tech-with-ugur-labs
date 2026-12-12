"""Steps 1, 2, 3 and 5 of the lecture: the messages alice encrypts.

The sender's plaintexts are windows cut from a book, so they are real
English; a seeded generator keeps every run repeatable.
"""

from __future__ import annotations

import random
from pathlib import Path

from app.ciphers.alphabet import normalise
from app.errors import KeyStoreError


def select_messages(
    source: str, *, seed: int, cipher: str, count: int, letters: int
) -> tuple[str, ...]:
    """Cuts `count` non-overlapping messages of `letters` letters from `source`."""
    # Only the letters A-Z are symbols, so spaces and punctuation go.
    text = normalise(source)
    # The windows must fit side by side; what is left over is the slack
    # that the random offsets are drawn from.
    slack = len(text) - count * letters
    if count < 1 or letters < 1 or slack < 0:
        raise KeyStoreError(
            f"cannot cut {count} messages of {letters} letters "
            f"from a source of {len(text)} letters"
        )
    # Each cipher gets its own generator, so changing one cipher's
    # messages never changes another's.
    rng = random.Random(f"{seed}:{cipher}")
    # Draw the gaps, sort them, then add i * letters to the i-th: the
    # windows keep their order and can never overlap.
    # offset_i = gap_i + i * letters, with gap_0 <= gap_1 <= ...
    gaps = sorted(rng.randint(0, slack) for _ in range(count))
    return tuple(
        text[gap + i * letters : gap + (i + 1) * letters] for i, gap in enumerate(gaps)
    )


def read_source(path: Path) -> str:
    """Reads the book the messages are cut from."""
    try:
        return path.read_text(encoding="utf-8")
    # A missing file and a file that is not UTF-8 text are equally unusable.
    except (OSError, UnicodeDecodeError) as err:
        raise KeyStoreError(f"cannot read the messages at {path}") from err
