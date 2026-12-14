"""Lecture step: the message format that makes known plaintext possible.

Every message starts with the same public header, like the lines a mail
program puts in front of the text. Anyone tapping the wire may guess it,
and that guess is the known plaintext the attacks start from.
"""

from __future__ import annotations

# Sender, recipient, a format line and a blank line: 64 bytes, the same in
# every message. 64 bytes is enough for each attack with bytes to spare
# for a check: the gcd rule for the secret modulus nearly always needs far
# fewer than the 15 or 16 whole words a header holds (the seeded count in
# attacks/lcg_solve_test.py), and the LFSR needs 2 * 127 + 64 = 318 of
# the 512 bits.
HEADER = b"From: alice\nTo: bob\nContent-Type: text/plain; charset=us-ascii\n\n"


def build_message(body: bytes) -> bytes:
    """Returns HEADER followed by `body`, the bytes that get encrypted."""
    return HEADER + body
