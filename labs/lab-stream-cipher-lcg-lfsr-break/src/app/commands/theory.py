"""Step 5 of the lecture, `make theory`: exact counting behind both attacks.

Run as eve: pure arithmetic, no keys and no messages. Five sections:
the two period theorems, the 2L rule of Berlekamp-Massey, the linear
complexity of random bits and the rate at which a gcd gives the modulus.
"""

from __future__ import annotations

import argparse
import secrets

from app.commands.render import Subparsers, labelled, table
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.theory.complexity import (
    below_threshold,
    expected_complexity,
    mean_random_complexity,
    settles_at_2l,
)
from app.theory.gcd_rate import gap_sentence, gcd_rate
from app.theory.lcg_count import count_full_period
from app.theory.lfsr_count import count_maximal
from app.tuning import (
    COMPLEXITY_TOLERANCE,
    GCD_TERMS,
    GCD_TRIALS,
    LFSR_COUNT_LENGTHS,
    RANDOM_BITS,
    RANDOM_TRIALS,
    THEORY_SEED,
    THRESHOLD_LENGTHS,
    THRESHOLD_MISSING,
    THRESHOLD_TRIALS,
)

# The modulus of item 1: small enough to step all mu * mu pairs.
LCG_COUNT_MODULUS = 2**8


def register(subparsers: Subparsers) -> None:
    """Adds `app theory` to the parser."""
    parser = subparsers.add_parser("theory", help="count what the two attacks rely on")
    parser.set_defaults(run=run)


def _section_period() -> None:
    """Item 1: steps every (alpha, beta) modulo 2^8 and compares with Hull-Dobell."""
    write_line("1. Period of the LCG modulo 2^8")
    write_line(
        "Every pair (alpha, beta) is stepped from the state 0 until it returns; "
        "a full period is a return after exactly 2^8 steps and not before. "
        "The count is compared with the Hull-Dobell conditions."
    )
    result = count_full_period(LCG_COUNT_MODULUS)
    table(
        ["pairs", "full period", "Hull-Dobell holds", "disagree"],
        [
            [
                str(result.pairs),
                str(result.full_period),
                str(result.predicted),
                str(result.disagreements),
            ]
        ],
    )


def _section_taps() -> None:
    """Section 2: steps every tap set of each length and counts the maximal ones."""
    write_line("2. Tap sets with the maximal period 2^L - 1")
    write_line(
        "Every tap set of length L (tau_L = 1, the other L - 1 taps free) is "
        "stepped from the window 1 until it returns; the count of those taking "
        "exactly 2^L - 1 steps is compared with phi(2^L - 1) / L."
    )
    rows = []
    for length in LFSR_COUNT_LENGTHS:
        result = count_maximal(length)
        rows.append(
            [
                str(result.length),
                str(result.tap_sets),
                str(result.maximal),
                str(result.predicted),
            ]
        )
    table(["L", "tap sets", "maximal", "phi(2^L - 1) / L"], rows)


def _section_threshold() -> None:
    """Section 3: counts wrong next-bit predictions from fewer than 2L bits."""
    write_line("3. Berlekamp-Massey given 2L bits, and fewer")
    write_line(
        f"For each L, {THRESHOLD_TRIALS} registers with irreducible taps and a "
        "non-zero start are cut after 2L - d bits; the table counts the trials "
        "in which the register Berlekamp-Massey returns gets the next bit wrong."
    )
    missing = (0, *THRESHOLD_MISSING)
    rows = []
    for length in THRESHOLD_LENGTHS:
        counts = [
            below_threshold(length, d, THRESHOLD_TRIALS, THEORY_SEED).wrong
            for d in missing
        ]
        rows.append([str(length), *(str(c) for c in counts)])
    table(["L", *(f"d = {d}" for d in missing)], rows)
    # Lambda = L at 2L bits and unchanged at 4L bits, in every trial.
    for length in THRESHOLD_LENGTHS:
        same = settles_at_2l(length, THRESHOLD_TRIALS, THEORY_SEED)
        write_line(
            f"L = {length}: Lambda equals L at 2L bits and at 4L bits "
            f"in all {THRESHOLD_TRIALS} trials: {'yes' if same else 'no'}"
        )


def _section_random() -> None:
    """Section 4: compares the mean complexity of random bits with the formula."""
    write_line("4. Linear complexity of random bits")
    write_line(
        f"The mean Lambda of {RANDOM_TRIALS} strings of {RANDOM_BITS} bits from "
        "the operating system's random source is compared with "
        "n/2 + (4 + n mod 2)/18 - 2^-n (n/3 + 2/9), n = the number of bits."
    )
    expected = float(expected_complexity(RANDOM_BITS))
    measured = mean_random_complexity(RANDOM_BITS, RANDOM_TRIALS, secrets.token_bytes)
    labelled("expected", f"{expected:.3f}", width=12)
    labelled("measured", f"{measured:.3f} (changes from run to run)", width=12)
    labelled("difference", f"{measured - expected:+.3f}", width=12)
    # Computed from the measured mean, so it changes from run to run too.
    within = "yes" if abs(measured - expected) <= COMPLEXITY_TOLERANCE else "no"
    write_line(
        f"Within {COMPLEXITY_TOLERANCE} of the expected value: {within} "
        "(changes from run to run)"
    )


def _section_gcd() -> None:
    """Section 5: prints the gcd rate next to 1/zeta(h), as measured."""
    write_line("5. How often h gcd terms give the modulus")
    write_line(
        f"For {GCD_TRIALS} keys per row, drawn as the secret-modulus key is "
        "drawn, the gcd G of h terms Delta_i * Delta_{i+2} - Delta_{i+1}^2 is "
        "compared with g * mu, g = gcd(Delta_0, mu). The share of keys with "
        "G = g * mu is printed next to 1/zeta(h)."
    )
    rows = []
    differences = []
    for terms in GCD_TERMS:
        result = gcd_rate(terms, GCD_TRIALS, THEORY_SEED)
        rate = result.exact / result.trials
        differences.append(rate - result.predicted)
        rows.append(
            [
                str(terms),
                f"{rate:.3f}",
                f"{result.predicted:.3f}",
                f"{rate - result.predicted:+.3f}",
            ]
        )
    table(["h", "G = g * mu", "1 / zeta(h)", "difference"], rows)
    write_line(gap_sentence(differences))


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints the five counting sections in the lecture's order."""
    # Pure arithmetic: no folder, key or message is read.
    del settings
    log.info("Counting...", command=args.command)
    for section in (
        _section_period,
        _section_taps,
        _section_threshold,
        _section_random,
        _section_gcd,
    ):
        section()
        write_line("")
