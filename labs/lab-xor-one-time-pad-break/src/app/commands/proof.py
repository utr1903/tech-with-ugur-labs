"""Step 2 of the lecture, `make proof`: perfect secrecy, shown by counting every case.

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
    boosted,
    check_perfect_secrecy,
    cipher_probability,
    posterior,
    prior_from_counts,
    ruled_out,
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


def _write_pair(prior: tuple[Fraction, ...], m: int, c: int, reason: str) -> None:
    """Prints one pair with its prior, posterior and the reason they differ."""
    write_line("")
    write_line(f"Message {m:#04x}, ciphertext {c:#04x}: {reason}")
    labelled("prior", _fraction(prior[m]), width=12)
    labelled("posterior", _fraction(posterior(prior, EVEN_KEYS, m, c)), width=12)


def _write_restricted(prior: tuple[Fraction, ...], short: SecrecyResult) -> None:
    """Explains the 128-key result with two witness pairs, all from the counts."""
    if short.witness is None:
        return
    # The first unequal pair names the ciphertext c we look at.
    c = short.witness[1]
    gone = ruled_out(prior, EVEN_KEYS, c)
    risen = boosted(prior, EVEN_KEYS, c)
    # The denominator: only bytes with prior above 0 could have been sent.
    seen = sum(1 for p in prior if p > 0)
    # With the lowest key bit 0, the lowest bit of c is that of m: every
    # message with the other lowest bit is impossible.
    write_line("")
    write_line(
        f"Take the ciphertext {c:#04x}. Of the {seen} byte values that occur "
        f"in the text, {len(gone)} are now ruled out, and {len(risen)} gain "
        "probability."
    )
    if gone:
        _write_pair(
            prior,
            gone[0],
            c,
            "m XOR c is odd, no key can map it to c, so the posterior is 0.",
        )
    if risen:
        _write_pair(
            prior,
            risen[0],
            c,
            "m XOR c is even, and the ruled-out probability moved here, "
            "so the posterior is above the prior.",
        )


def _write_full(prior: tuple[Fraction, ...], full: SecrecyResult) -> None:
    """States the 256-key result, claiming only what the count found."""
    # Pr[C = c] = 1/256 for every c is what hides m under the full key.
    chances = {cipher_probability(prior, UNIFORM_KEYS, c) for c in range(256)}
    opening = "With 256 keys"
    if len(chances) == 1:
        opening += f" every ciphertext has probability {next(iter(chances))}, and"
    # The claim rests on the count itself, not on the 1/256 above.
    if full.equal == full.pairs:
        write_line(f"{opening} every pair is unchanged: c tells nothing about m.")
    else:
        write_line(f"With 256 keys {full.equal} of {full.pairs} pairs stay equal.")


def _write_short(prior: tuple[Fraction, ...], short: SecrecyResult) -> None:
    """Splits the 128-key equal pairs into unseen and seen messages."""
    # Bytes that never occur keep prior 0 and posterior 0, so they stay
    # equal: one such pair per unseen byte and per possible ciphertext.
    unseen = sum(1 for p in prior if p == 0)
    ciphertexts = short.pairs // 256
    trivial = ciphertexts * unseen
    rest = short.equal - trivial
    head = f"With 128 keys {short.equal} of {short.pairs} pairs stay equal"
    # No equal pair left over means c moves every message that can occur.
    if rest == 0:
        write_line(
            f"{head}, and all of them have a message that never occurs in the "
            f"text ({ciphertexts} x {unseen} = {trivial}; prior 0 stays 0)."
        )
    else:
        write_line(
            f"{head}: {ciphertexts} x {unseen} = {trivial} have a message that "
            f"never occurs in the text (prior 0 stays 0), and {rest} have a "
            "message that does occur."
        )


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
    _write_full(prior, full)
    _write_short(prior, short)
    _write_restricted(prior, short)

    # Two bytes under one one-byte key: the key repeats, so the count falls.
    write_line("")
    count = two_byte_consistent((0, 0))
    write_line(
        f"Two-byte messages, one key used twice: {count} of {256 * 256} "
        "messages stay possible for any ciphertext."
    )
