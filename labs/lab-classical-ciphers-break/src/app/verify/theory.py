"""`make verify`, the "theory matches measurement" group.

Three claims are tested: English has an index of coincidence near
0.0667, a cipher that only relabels letters leaves that index exactly
unchanged, and a Vigenere key of period L pulls it down by a formula
that depends only on L. The experiment encrypts one fixed plaintext as
one continuous stream under keys of growing period.
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.attacks.findings import Finding
from app.ciphers import vigenere
from app.ciphers.alphabet import LETTERS, to_symbols
from app.ciphers.periodicity import smallest_period
from app.keys.store import Sent
from app.stats.coincidence import expected_index, index_of_coincidence
from app.stats.english import English
from app.tuning import ENGLISH_IC, ENGLISH_IC_TOLERANCE, IC_EXPERIMENT_TOLERANCE
from app.verify.checks import Check

# The key periods of the experiment: each doubles the one before.
PERIODS = (1, 2, 4, 8, 16)

# Independent random keys drawn per period. The formula is an expectation
# over random keys, so a single key can stray from it by chance (about
# one standard deviation at the longer periods); the mean of many keys
# sits close to the expectation, so a healthy lab does not fail by luck.
KEYS_PER_PERIOD = 32


@dataclass(frozen=True)
class IndexPoint:
    """One period of the experiment: the mean measured and predicted index."""

    period: int
    measured: float
    expected: float


def draw_key(period: int, rng: random.Random) -> tuple[int, ...]:
    """Draws a random key over Z_26 whose smallest period is exactly `period`."""
    # A key such as (3, 3) has period 1, which would measure the wrong
    # row of the experiment, so it is drawn again.
    while True:
        key = tuple(rng.randrange(LETTERS) for _ in range(period))
        if smallest_period(bytes(key)) == period:
            return key


def index_experiment(
    plaintext: Sequence[int], *, rng: random.Random
) -> tuple[IndexPoint, ...]:
    """Measures the mean index of `plaintext` as one stream under each period."""
    # N, the letters of the whole stream (L is the period below).
    total = len(plaintext)
    # kappa_plain is the plaintext's own index, the input of the formula.
    kappa_plain = index_of_coincidence(plaintext, LETTERS)
    points: list[IndexPoint] = []
    for period in PERIODS:
        # One continuous stream per key: c_i = (m_i + k_{i mod L}) mod 26
        # with no restart, so the formula's N and L describe the whole text.
        indices = [
            index_of_coincidence(
                vigenere.encrypt(plaintext, draw_key(period, rng), LETTERS), LETTERS
            )
            for _ in range(KEYS_PER_PERIOD)
        ]
        points.append(
            IndexPoint(
                period,
                # The formula is an expectation over keys, so compare the mean.
                sum(indices) / KEYS_PER_PERIOD,
                # E[kappa] = (N-L)/(L(N-1)) kappa_plain + (L-1)N/(L(N-1)) (1/26)
                expected_index(total, period, kappa_plain, LETTERS),
            )
        )
    return tuple(points)


def _missing(name: str, steps: str) -> Check:
    """Builds the FAIL of a check whose session or finding does not exist."""
    return Check(name, False, f"not run: needs {steps}")


def _corpus_check(english: English) -> Check:
    """Checks that the statistics corpus has the index of English."""
    gap = abs(english.index - ENGLISH_IC)
    return Check(
        "theory-corpus-index",
        gap <= ENGLISH_IC_TOLERANCE,
        f"index {english.index:.4f}, English {ENGLISH_IC} +/- {ENGLISH_IC_TOLERANCE}",
    )


def _relabelling_check(
    cipher: str, sent: Sent | None, captured: Sequence[str] | None
) -> Check:
    """Checks that a letter-for-letter cipher leaves the index exactly equal."""
    name = f"theory-{cipher}-index"
    if sent is None or captured is None:
        return _missing(name, f"`make {cipher}`")
    plain_text, cipher_text = "".join(sent.messages), "".join(captured)
    # With under two letters there is no index, and equality of nothing
    # is not evidence.
    if len(plain_text) < 2 or len(cipher_text) < 2:
        return Check(name, False, "no text to measure: the session or capture is empty")
    plain = index_of_coincidence(to_symbols(plain_text), LETTERS)
    cipher_index = index_of_coincidence(to_symbols(cipher_text), LETTERS)
    # The index is built from integer counts, and relabelling letters
    # only permutes the counts, so the two values are exactly equal.
    return Check(
        name,
        cipher_index == plain,
        f"ciphertext {cipher_index:.6f}, plaintext {plain:.6f}",
    )


def _length_check(sent: Sent | None, finding: Finding | None) -> Check:
    """Checks that the key length Eve estimated is the real one."""
    name = "theory-vigenere-key-length"
    if sent is None or finding is None:
        return _missing(name, "`make vigenere` and `make break-vigenere`")
    return Check(
        name,
        len(finding.key) == len(sent.key),
        f"estimated {len(finding.key)}, real {len(sent.key)}",
    )


def _point_checks(points: Sequence[IndexPoint]) -> tuple[Check, ...]:
    """Checks every experiment point against the formula's prediction."""
    # Without points the vigenere session was missing, so say which step.
    if not points:
        return (_missing("theory-index-experiment", "`make keys` and `make vigenere`"),)
    return tuple(
        Check(
            f"theory-index-period-{p.period}",
            abs(p.measured - p.expected) <= IC_EXPERIMENT_TOLERANCE,
            f"measured {p.measured:.4f}, formula {p.expected:.4f}, "
            f"gap {abs(p.measured - p.expected):.4f} "
            f"(at most {IC_EXPERIMENT_TOLERANCE})",
        )
        for p in points
    )


def check_theory(
    english: English,
    sents: Mapping[str, Sent],
    captures: Mapping[str, Sequence[str]],
    findings: Mapping[str, Finding],
    points: Sequence[IndexPoint],
) -> tuple[Check, ...]:
    """Runs every theory check; a missing input fails and names its step."""
    return (
        _corpus_check(english),
        _relabelling_check("caesar", sents.get("caesar"), captures.get("caesar")),
        _relabelling_check(
            "substitution", sents.get("substitution"), captures.get("substitution")
        ),
        _length_check(sents.get("vigenere"), findings.get("vigenere")),
        *_point_checks(points),
    )
