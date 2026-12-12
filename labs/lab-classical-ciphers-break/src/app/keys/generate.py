"""Before step 1 of the lecture: the secret keys, all from one seed.

Sender and receiver need keys for every cipher; drawing them from a
seeded generator makes a whole run repeatable while looking random.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from app.ciphers.alphabet import BYTES, LETTERS
from app.ciphers.periodicity import smallest_period


@dataclass(frozen=True)
class KeySet:
    """Every key of one run: the letter ciphers and the two disk ciphers."""

    seed: int
    shift: int
    substitution: tuple[int, ...]
    vigenere: tuple[int, ...]
    disk_shift: int
    disk_vigenere: tuple[int, ...]


def _draw_key(rng: random.Random, lengths: range, alphabet: int) -> tuple[int, ...]:
    """Draws a key of a random length from `lengths` over Z_alphabet."""
    # A key that repeats itself (such as 1,2,1,2,1) would make "the key
    # length" ambiguous, so it is drawn again until its smallest period
    # is its whole length.
    while True:
        length = rng.choice(lengths)
        key = tuple(rng.randrange(alphabet) for _ in range(length))
        if smallest_period(bytes(key)) == length:
            return key


def generate_keys(seed: int) -> KeySet:
    """Draws every key of a run from one `random.Random(seed)`."""
    # One generator, one fixed order of draws: shift, substitution,
    # Vigenere, disk shift, disk Vigenere. Changing the order would
    # change every key, so the order is part of the lab's contract.
    rng = random.Random(seed)
    # A shift of 0 leaves the text unchanged, so the key is 1..n-1.
    shift = rng.randrange(1, LETTERS)
    # A uniform random permutation of 0..25 is a substitution key.
    table = list(range(LETTERS))
    rng.shuffle(table)
    # A Vigenere key of L = 5..12 letters, long enough to need the attack.
    vigenere = _draw_key(rng, range(5, 13), LETTERS)
    # The disk keys are bytes, k in 1..255 and L = 8..16.
    disk_shift = rng.randrange(1, BYTES)
    disk_vigenere = _draw_key(rng, range(8, 17), BYTES)
    return KeySet(seed, shift, tuple(table), vigenere, disk_shift, disk_vigenere)


def generate_control_key(seed: int, length: int) -> tuple[int, ...]:
    """Draws the one-time key of the control case: `length` random symbols."""
    # Its own generator keeps the control key independent of the other
    # keys: it does not change when their drawing order changes.
    rng = random.Random(f"{seed}:control")
    # k_i in Z_26, drawn independently for every position i. Seeded so a
    # run repeats: pseudo-random, not truly random, so this is not a real
    # one-time pad (its key space is the seed space).
    return tuple(rng.randrange(LETTERS) for _ in range(length))
