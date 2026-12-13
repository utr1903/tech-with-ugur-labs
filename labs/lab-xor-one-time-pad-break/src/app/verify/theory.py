"""`make verify`, the "theory matches measurement" group.

Three claims are tested. The exact counting of `make proof` (step 2)
gives the results the proof predicts. Under a restarted pad (step 3)
c_1 XOR c_2 = m_1 XOR m_2, bit for bit. And for a repeating key (step 5)
the mean Hamming distance between a ciphertext and itself shifted by s
is the prose value sum_b 2 p_b (1 - p_b) when L divides s, and 4 bits
per byte otherwise, measured on known prose under random keys.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass

from app.errors import LabError
from app.net.capture import Captured
from app.secrecy.counting import (
    EVEN_KEYS,
    UNIFORM_KEYS,
    check_perfect_secrecy,
    prior_from_counts,
    two_byte_consistent,
)
from app.stats.byte_model import build_byte_model, expected_hamming_per_byte
from app.tuning import HAMMING_TOLERANCE, MAX_SHIFT
from app.verify.checks import Check
from app.xor.core import xor_bytes, xor_cycle
from app.xor.periodicity import smallest_period

# The key lengths of the experiment: each doubles the one before.
LENGTHS = (4, 8, 16, 32)

# Random keys per length. At shifts that are not multiples of L a single
# key gives only L distinct differences k_j XOR k_{j+s}, so one key can
# stray; the mean of 32 keys sits close to 4 bits.
KEYS_PER_LENGTH = 32

# Bits per byte between two independent uniformly random bytes.
RANDOM_DISTANCE = 4.0


@dataclass(frozen=True)
class HammingPoint:
    """One key length: mean distance at multiples of L, elsewhere, and E[d_H]."""

    length: int
    on_multiples: float
    elsewhere: float
    expected: float


def check_uniform_key(counts: Sequence[int]) -> Check:
    """Checks Pr[M = m | C = c] = Pr[M = m] for every pair under 256 keys."""
    try:
        result = check_perfect_secrecy(prior_from_counts(counts), UNIFORM_KEYS)
    except LabError as err:
        return Check("uniform key", False, f"cannot count: {err}")
    return Check(
        "uniform key",
        result.equal == result.pairs == 65536,
        f"{result.equal} of {result.pairs} pairs keep their prior",
    )


def check_one_bit_fixed(counts: Sequence[int]) -> Check:
    """Checks that 128 keys keep only the pairs of bytes that never occur."""
    try:
        result = check_perfect_secrecy(prior_from_counts(counts), EVEN_KEYS)
    except LabError as err:
        return Check("one bit fixed", False, f"cannot count: {err}")
    # A byte with prior 0 keeps posterior 0 for each of the 256 ciphertexts;
    # every other pair moves: the 128 keys keep the lowest bit of m in c.
    unseen = sum(1 for c in counts if c == 0)
    return Check(
        "one bit fixed",
        result.pairs == 65536 and result.equal == 256 * unseen,
        f"{result.equal} of {result.pairs} pairs keep their prior "
        f"(256 x {unseen} bytes that never occur)",
    )


def check_one_byte_key() -> Check:
    """Checks that a one-byte key used twice leaves 256 messages per ciphertext."""
    # One ciphertext per first byte, each with a different second byte.
    counts = {two_byte_consistent((c, 255 - c)) for c in range(256)}
    # One number when every ciphertext agrees, else the range found.
    fit = f"{min(counts)}" if len(counts) == 1 else f"{min(counts)} to {max(counts)}"
    return Check(
        "one-byte key",
        counts == {256},
        f"{fit} of 65536 messages fit each of 256 ciphertexts",
    )


def check_pad_cancels(frames: Sequence[Captured], messages: Sequence[bytes]) -> Check:
    """Checks c_1 XOR c_2 = m_1 XOR m_2 on the first two restart frames."""
    if len(frames) < 2 or len(messages) < 2:
        return Check("pad cancels", False, "fewer than two restart frames")
    # Each frame must carry its whole message, or the check would only
    # compare a prefix; and comparing zero bytes proves nothing.
    lengths = [len(f.ciphertext) for f in frames[:2]]
    if lengths != [len(m) for m in messages[:2]]:
        return Check("pad cancels", False, "a frame's length differs from its message")
    n = min(lengths)
    if n == 0:
        return Check("pad cancels", False, "an empty message leaves nothing to compare")
    c = xor_bytes(frames[0].ciphertext[:n], frames[1].ciphertext[:n])
    # c_1 XOR c_2 = m_1 XOR m_2: the pad cancels
    m = xor_bytes(messages[0][:n], messages[1][:n])
    return Check("pad cancels", c == m, f"c_1 XOR c_2 = m_1 XOR m_2 over {n} bytes")


def _draw_key(length: int, rng: random.Random) -> bytes:
    """Draws a random key whose smallest period is exactly `length`."""
    # A key such as 0x0101 has period 1 and would measure the wrong row.
    while True:
        key = rng.randbytes(length)
        if smallest_period(key) == length:
            return key


def _mean_distances(ciphertext: bytes) -> tuple[float, ...]:
    """Mean bits per byte between `ciphertext` and itself shifted by 1..MAX_SHIFT."""
    n = len(ciphertext)
    # d_H(a, b) = wt(a XOR b), here on big integers: the same count, fast.
    return tuple(
        (int.from_bytes(ciphertext[:-s]) ^ int.from_bytes(ciphertext[s:])).bit_count()
        / (n - s)
        for s in range(1, MAX_SHIFT + 1)
    )


def hamming_experiment(plaintext: bytes, seed: int) -> tuple[HammingPoint, ...]:
    """Measures the mean distances of `plaintext` under random keys of each length."""
    # Its own generator keeps the experiment's keys independent of the lab's.
    rng = random.Random(f"{seed}:hamming")
    # E[d_H] = sum_b 2 p_b (1 - p_b), with p_b from this same plaintext.
    expected = expected_hamming_per_byte(build_byte_model(plaintext))
    points: list[HammingPoint] = []
    for length in LENGTHS:
        on: list[float] = []
        off: list[float] = []
        for _ in range(KEYS_PER_LENGTH):
            # One continuous stream: c_i = m_i XOR k_(i mod L), no restart.
            means = _mean_distances(xor_cycle(plaintext, _draw_key(length, rng)))
            shifts = range(1, MAX_SHIFT + 1)
            hits = [d for s, d in zip(shifts, means, strict=True) if s % length == 0]
            miss = [d for s, d in zip(shifts, means, strict=True) if s % length]
            on.append(sum(hits) / len(hits))
            off.append(sum(miss) / len(miss))
        # The formula is an expectation over keys, so compare the mean.
        points.append(
            HammingPoint(length, sum(on) / len(on), sum(off) / len(off), expected)
        )
    return tuple(points)


def check_hamming(points: Sequence[HammingPoint]) -> Check:
    """Checks every point within HAMMING_TOLERANCE of E[d_H] and of 4 bits."""
    if not points:
        return Check("Hamming distance", False, "no measurement")
    # The two claims can only be told apart if their targets lie further
    # apart than the two tolerances: 4 - E[d_H] > 2 x HAMMING_TOLERANCE.
    apart = all(RANDOM_DISTANCE - p.expected > 2 * HAMMING_TOLERANCE for p in points)
    within = all(
        abs(p.on_multiples - p.expected) <= HAMMING_TOLERANCE
        and abs(p.elsewhere - RANDOM_DISTANCE) <= HAMMING_TOLERANCE
        for p in points
    )
    if not apart:
        return Check(
            "Hamming distance",
            False,
            f"expected {points[0].expected:.3f} and {RANDOM_DISTANCE:.0f} are not "
            f"{2 * HAMMING_TOLERANCE:.2f} apart: the plaintext has no structure",
        )
    passed = within
    measured = ", ".join(
        f"L={p.length} {p.on_multiples:.3f}/{p.elsewhere:.3f}" for p in points
    )
    return Check(
        "Hamming distance",
        passed,
        f"expected {points[0].expected:.3f} at multiples of L / "
        f"{RANDOM_DISTANCE:.0f} elsewhere, measured {measured} "
        f"(within {HAMMING_TOLERANCE})",
    )
