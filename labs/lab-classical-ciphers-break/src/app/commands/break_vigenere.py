"""Steps 3 and 5 of the lecture, `make break-vigenere` and
`make break-control`: Eve breaks Vigenere, and fails on the control.

The key length shows in the index of coincidence of the columns. For
the one-time pad nothing stands out, and the lab says so plainly.
"""

from __future__ import annotations

from app.attacks.findings import Finding, write_finding
from app.attacks.key_length import KeyLengthEstimate
from app.attacks.vigenere_attack import break_vigenere
from app.ciphers.alphabet import to_letters, to_symbols
from app.commands.render import labelled, letters_key, preview, table
from app.logging_setup import Logger
from app.net.capture import read_capture
from app.output import write_line
from app.settings import Settings
from app.stats.english import load_english
from app.tuning import COLUMN_IC_THRESHOLD, MIN_COLUMN_LETTERS


def _show_evidence(estimate: KeyLengthEstimate) -> None:
    """Prints the evidence per candidate length, marking the chosen one."""
    rows = [
        (
            str(length),
            f"{estimate.column_index[length]:.4f}",
            str(estimate.kasiski_votes[length]),
            "<- chosen" if length == estimate.length else "",
        )
        for length in range(1, len(estimate.column_index))
    ]
    table(("length", "column IC", "Kasiski", ""), rows)


def _distrust_reason(estimate: KeyLengthEstimate, letters: int) -> str:
    """Says in one line why no key length can be trusted."""
    length = estimate.length
    # The chosen length crossed the threshold, so the reason is not the
    # index but how few letters each of its columns held: total / L.
    if estimate.column_index[length] >= COLUMN_IC_THRESHOLD:
        return (
            f"No key length stands out: length {length} crosses "
            f"{COLUMN_IC_THRESHOLD} only on columns of {letters // length} letters, "
            f"too few to trust ({MIN_COLUMN_LETTERS} needed)."
        )
    # Otherwise no length reached the threshold at all.
    return "No key length stands out: no column looks like English."


def break_vigenere_target(target: str, settings: Settings, log: Logger) -> None:
    """Breaks captured `vigenere` or `control` traffic; records the finding."""
    # Eve's only inputs: the capture and the public English statistics.
    captured = read_capture(settings.capture_dir, target)
    english = load_english(settings.statistics_file, log=log)
    # Each message stays separate: the key restarts at every message.
    messages = tuple(to_symbols(c) for c in captured)
    result = break_vigenere(messages, english.letters, log=log)
    plaintexts = tuple(to_letters(p) for p in result.plaintexts)
    estimate = result.estimate
    # Record the finding before showing it, as the other breaks do.
    write_finding(
        Finding(target, result.key, plaintexts, estimate.confident),
        settings.findings_dir,
        log=log,
    )
    letters = sum(len(m) for m in messages)
    write_line(f"Breaking {target} from {letters} captured letters, no key")
    _show_evidence(estimate)
    # English columns reach about 0.0667; random columns sit near 1/26.
    write_line(
        f"  English columns reach {COLUMN_IC_THRESHOLD} or more; random ones ~0.038"
    )
    # A confident length means the key and plaintext can be shown as
    # results; otherwise the reader must be told not to trust them, which
    # is the whole point of the control case.
    if estimate.confident:
        labelled("key length", str(estimate.length))
        labelled("key", letters_key(result.key))
    else:
        write_line(_distrust_reason(estimate, letters))
        write_line("The output below should not be trusted.")
        labelled("best guess", letters_key(result.key))
    labelled("recovered", preview(plaintexts[0]))
