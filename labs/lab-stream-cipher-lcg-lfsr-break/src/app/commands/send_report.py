"""What `app send` shows for steps 1 to 3 and 6 of the lecture.

Everything printed here is public on the wire or a count: the generator's
family, the header, offsets, lengths, ciphertext and bob's receipt. No
number of a key and no plaintext after the header is ever shown.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.commands.render import labelled, preview, table
from app.net.alice import Receipt
from app.net.capture import Captured
from app.net.format import HEADER
from app.net.sessions import SESSIONS
from app.output import write_line

# One line per session saying which generator makes the keystream; the
# reader sees the family and what is secret, never a key.
_FAMILY = dict(
    zip(
        SESSIONS,
        (
            "LCG, rho_{i+1} = (alpha * rho_i + beta) mod 2^32: the modulus is public",
            "LCG, rho_{i+1} = (alpha * rho_i + beta) mod mu: the modulus is secret too",
            "LFSR: its length, taps and state are all secret",
            "hash counter, block j = SHA-256(key || j)",
        ),
        strict=True,
    )
)


def family_line(session: str) -> str:
    """Names the generator a session's keystream comes from."""
    return f"Generator: {_FAMILY[session]}"


def header_line() -> str:
    """Shows the public header with its line breaks visible as \\n."""
    # The same 64 bytes start every message; \n makes the breaks visible.
    return HEADER.decode("ascii").replace("\n", "\\n")


def overlap_free(start: int, frames: Sequence[Captured]) -> bool:
    """Tells whether the frames' keystream ranges are disjoint and start at `start`."""
    # Each message spends offset .. offset + len(c) - 1; the ranges are
    # disjoint when every one begins where the previous one ended.
    expected = start
    for frame in frames:
        if frame.offset != expected:
            return False
        expected = frame.offset + len(frame.ciphertext)
    return True


def report_session(
    session: str,
    start: int,
    frames: Sequence[Captured],
    used: int,
    receipt: Receipt,
) -> None:
    """Writes the generator, the header, one row per message and bob's receipt."""
    write_line(family_line(session))
    labelled("header", header_line(), width=8)
    # Offsets and lengths are public; only the key bytes are secret.
    table(
        ("message", "offset", "length", "ciphertext"),
        [
            (str(i), str(f.offset), str(len(f.ciphertext)), preview(f.ciphertext.hex()))
            for i, f in enumerate(frames, start=1)
        ],
    )
    write_line(f"bob opened {receipt.matched} of {len(frames)} messages")
    if start > 0:
        write_line(f"continues at keystream byte {start}; nothing starts again")
    # Computed from the frames, not asserted: the verdict can be "overlap".
    if overlap_free(start, frames):
        write_line(f"keystream bytes used so far: {used} (none used twice)")
    else:
        write_line(f"keystream bytes used so far: {used} (some used twice)")
