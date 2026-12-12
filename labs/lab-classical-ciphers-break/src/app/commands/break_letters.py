"""Steps 1 and 2 of the lecture, `make break-caesar` and
`make break-substitution`: Eve breaks Caesar and substitution.

Eve reads only the capture and the public statistics of English. She
needs no key: letter frequencies alone give the secret away.
"""

from __future__ import annotations

import hashlib
import random

from app.attacks.findings import Finding, write_finding
from app.attacks.hill_climb import break_substitution
from app.attacks.shift_attack import break_shift
from app.ciphers import shift
from app.ciphers.alphabet import LETTERS, to_letters, to_symbols
from app.commands.render import labelled, preview
from app.logging_setup import Logger
from app.net.capture import read_capture
from app.output import write_line
from app.settings import Settings
from app.stats.chi_squared import chi_squared
from app.stats.english import English, load_english
from app.stats.frequencies import counts


def split_by_lengths(text: str, lengths: tuple[int, ...]) -> tuple[str, ...]:
    """Cuts `text` back into messages of the given lengths."""
    # The messages were joined in order, so cumulative lengths cut them apart.
    parts: list[str] = []
    start = 0
    for length in lengths:
        parts.append(text[start : start + length])
        start += length
    return tuple(parts)


def _shift_scores(joined: tuple[int, ...], english: English) -> list[float]:
    """Scores every shift key: chi-squared of its decryption against English."""
    # chi2(k) = sum_i (O_i - E_i)^2 / E_i for the decryption under k
    return [
        chi_squared(counts(shift.decrypt(joined, k, LETTERS), LETTERS), english.letters)
        for k in range(LETTERS)
    ]


def break_caesar(settings: Settings, log: Logger) -> None:
    """Breaks the captured Caesar traffic and records the finding."""
    # Eve's only inputs: the capture and the public English statistics.
    captured = read_capture(settings.capture_dir, "caesar")
    english = load_english(settings.statistics_file, log=log)
    # One long ciphertext gives the letter counts the most signal.
    joined = to_symbols("".join(captured))
    result = break_shift(joined, english.letters)
    # The runner-up shows the reader how far ahead the winner is: one
    # small chi-squared and 25 large ones.
    scores = _shift_scores(joined, english)
    runner_up = min(
        (k for k in range(LETTERS) if k != result.key), key=scores.__getitem__
    )
    # The verifier compares message by message, so cut the one long
    # decryption back into the lengths the messages had on the wire.
    plaintexts = split_by_lengths(
        to_letters(result.plaintext), tuple(len(c) for c in captured)
    )
    # Leave the finding behind first, so the result exists even if the
    # reader's terminal output below is cut short.
    write_finding(
        Finding("caesar", (result.key,), plaintexts, True),
        settings.findings_dir,
        log=log,
    )
    write_line(f"Breaking Caesar from {len(joined)} captured letters, no key")
    labelled(
        "best key",
        f"{to_letters((result.key,))}  (shift {result.key}; "
        f"chi-squared {scores[result.key]:.1f}; "
        f"runner-up key {runner_up} at {scores[runner_up]:.1f})",
    )
    labelled("recovered", preview(plaintexts[0]))


def break_substitution_target(settings: Settings, log: Logger) -> None:
    """Breaks the captured substitution traffic and records the finding."""
    # Eve's only inputs: the capture and the public English statistics.
    captured = read_capture(settings.capture_dir, "substitution")
    english = load_english(settings.statistics_file, log=log)
    text = "".join(captured)
    # The climb's randomness comes only from the ciphertext, so the same
    # traffic always gives the same answer.
    rng = random.Random(hashlib.sha256(text.encode()).digest())
    result = break_substitution(to_symbols(text), english, rng=rng, log=log)
    # Same cut as for Caesar: one decryption back into per-message plaintexts.
    plaintexts = split_by_lengths(
        to_letters(result.plaintext), tuple(len(c) for c in captured)
    )
    # Record the finding before showing it, as for Caesar.
    write_finding(
        Finding("substitution", result.key, plaintexts, True),
        settings.findings_dir,
        log=log,
    )
    write_line(f"Breaking substitution from {len(text)} captured letters, no key")
    labelled("plain", to_letters(range(LETTERS)))
    labelled("cipher", to_letters(result.key))
    labelled("recovered", preview(plaintexts[0]))
