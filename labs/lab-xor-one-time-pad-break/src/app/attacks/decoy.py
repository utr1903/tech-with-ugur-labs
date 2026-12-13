"""Step 6 of the lecture, the decoy: a key that makes any ciphertext say anything.

Under a one-time pad every message of the right length is equally
possible, so for any wished-for message m' there is a key k' that
opens the captured ciphertext to it: k' = c XOR m'. Nothing in c
tells k' from the real pad, which is why c alone proves nothing.
"""

from __future__ import annotations

from app.xor.core import xor_bytes

# One harmless sentence, plain ASCII, the message the decoy key shows.
DECOY_TEXT = b"The weather was mild, so we took a long walk by the river after lunch."


def fit(text: bytes, length: int) -> bytes:
    """Repeats `text` with one space between copies, cut to `length` bytes."""
    # Enough copies to pass `length`; the cut then trims the last one.
    copies = length // (len(text) + 1) + 1
    return b" ".join([text] * copies)[:length]


def decoy_key(ciphertext: bytes, decoy: bytes) -> bytes:
    """Returns the key that opens `ciphertext` to `decoy`."""
    # This returns the real pad bytes exactly when the decoy equals the
    # real message, which is why the decoy is a fixed sentence unrelated
    # to the traffic: Eve never has to guess the message.
    # k' = c XOR m', so c XOR k' = c XOR c XOR m' = m'
    return xor_bytes(ciphertext, decoy)
