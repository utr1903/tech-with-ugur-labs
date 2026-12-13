"""`make proof`: perfect secrecy, shown by counting every case.

Run as eve: pure arithmetic on the corpus byte counts, no keys and no
messages. This step, not the running system, is where perfect secrecy
is shown.
"""

from __future__ import annotations

import argparse
from fractions import Fraction

from app.commands.render import Subparsers, labelled, table
from app.logging_setup import Logger
from app.output import write_line
from app.secrecy.counting import (
    EVEN_KEYS,
    UNIFORM_KEYS,
    SecrecyResult,
    check_perfect_secrecy,
    posterior,
    prior_from_counts,
    two_byte_consistent,
)
from app.settings import Settings
from app.stats.english import load_english

# Decimal places shown next to each fraction.
DECIMALS = 8


def register(subparsers: Subparsers) -> None:
    """Adds `app proof` to the parser."""
    parser = subparsers.add_parser("proof", help="check perfect secrecy by counting")
    parser.set_defaults(run=run)


def _fraction(value: Fraction) -> str:
    """Writes an exact fraction followed by its decimal."""
    return f"{value} (= {float(value):.{DECIMALS}f})"


def _write_witness(prior: tuple[Fraction, ...], result: SecrecyResult) -> None:
    """Prints one pair whose posterior differs from its prior."""
    if result.witness is None:
        return
    m, c = result.witness
    write_line("")
    write_line(
        f"Witness pair under the {len(EVEN_KEYS)} keys: "
        f"message {m:#04x}, ciphertext {c:#04x}."
    )
    labelled("prior", _fraction(prior[m]), width=12)
    labelled("posterior", _fraction(posterior(prior, EVEN_KEYS, m, c)), width=12)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Counts the pairs under both key spaces and the two-byte messages."""
    log.info("Checking perfect secrecy...", command=args.command)
    # The prior Pr[M = m] is how often each byte occurs in English text.
    english = load_english(settings.statistics_file, log=log)
    prior = prior_from_counts(english.bytes_model.counts)
    full = check_perfect_secrecy(prior, UNIFORM_KEYS)
    short = check_perfect_secrecy(prior, EVEN_KEYS)

    write_line("Does seeing the ciphertext c change what we know about the message m?")
    write_line("We check every pair (m, c) of one-byte messages and ciphertexts.")
    write_line("")
    table(
        ["key space", "number of keys", "pairs checked", "posterior equals prior"],
        [
            [
                "all 8 bits",
                f"{len(UNIFORM_KEYS)} keys",
                str(full.pairs),
                str(full.equal),
            ],
            [
                "lowest bit fixed to 0",
                f"{len(EVEN_KEYS)} keys",
                str(short.pairs),
                str(short.equal),
            ],
        ],
    )
    write_line("")
    write_line("With 256 keys every pair is unchanged: c tells nothing about m.")
    write_line("With 128 keys the lowest bit of c is the lowest bit of m: it leaks.")
    write_line(
        "The pairs still equal are bytes that never occur in English: prior 0 stays 0."
    )
    _write_witness(prior, short)

    # Two bytes under one one-byte key: the key repeats, so the count falls.
    write_line("")
    count = two_byte_consistent((0, 0))
    write_line(
        f"Two-byte messages, one key used twice: {count} of {256 * 256} "
        "messages stay possible for any ciphertext."
    )
