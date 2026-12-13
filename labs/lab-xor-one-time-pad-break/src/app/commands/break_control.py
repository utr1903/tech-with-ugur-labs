"""Step 6 of the lecture, `make break-otp`: every attack against the pad used properly.

Eve runs each attack of the lab on the one-time pad session and its disk
image, then shows a decoy key. She reads only the capture, the image and
the public statistics of English: no key, no message, no seed. She does
not know the truth, so she prints what each attack produced and nothing
that claims it was right or wrong.
"""

from __future__ import annotations

from app.attacks.column_solve import solve_columns
from app.attacks.cribdrag import best_placements
from app.attacks.decoy import DECOY_TEXT, decoy_key, fit
from app.attacks.distinct import distinct_sectors
from app.attacks.findings import (
    ColumnFinding,
    ControlFinding,
    CribFinding,
    DiskFinding,
    write_finding,
)
from app.attacks.hamming_length import estimate_key_length
from app.attacks.key_bytes import recover_key
from app.attacks.zero_padding import key_from_padding
from app.commands.break_wire import pair_of
from app.commands.render import as_text, hex_key, labelled, preview
from app.logging_setup import Logger
from app.net.capture import read_capture
from app.output import write_line
from app.settings import Settings
from app.stats.byte_model import ByteModel
from app.stats.english import load_english
from app.tuning import CRIBS
from app.vault.images import read_image

# The session and image of the control.
_SESSION = "otp"
# Bits per byte of two independent random bytes: what no key length can beat.
_RANDOM_DISTANCE = 4


def break_control_target(settings: Settings, log: Logger) -> None:
    """Runs every attack on the one-time pad, shows the decoy, saves it all."""
    # Eve's only inputs: what the wire carried and the stolen image.
    frames = read_capture(settings.capture_dir, _SESSION)
    first, second = pair_of(frames, _SESSION)
    image = read_image(settings.disk_dir, _SESSION, log=log)
    english = load_english(settings.statistics_file, log=log)
    # Every ciphertext is aligned at position 0, exactly as against the
    # restarted pad: Eve cannot tell whether that alignment is right.
    ciphertexts = tuple(f.ciphertext for f in frames)
    crib = CribFinding(best_placements(first, second, CRIBS, english.ngrams))
    columns = ColumnFinding(solve_columns(ciphertexts, english.bytes_model).plaintexts)
    disk, lowest = _attack_disk(image, english.bytes_model)
    decoy = fit(DECOY_TEXT, len(ciphertexts[0]))
    finding = ControlFinding(
        crib, columns, disk, decoy, decoy_key(ciphertexts[0], decoy)
    )
    # Leave the finding behind first, so it exists even if output is cut.
    write_finding(_SESSION, finding, settings.findings_dir, log=log)
    _show_wire(crib, columns, len(ciphertexts))
    _show_disk(disk, lowest)
    _show_decoy(finding)
    _show_summary(disk)


def _attack_disk(image: bytes, model: ByteModel) -> tuple[DiskFinding, float]:
    """Runs both disk attacks; returns the finding and the smallest distance."""
    kept = distinct_sectors(image)
    estimate = estimate_key_length(kept)
    # A key from an estimate nobody trusts would be a made-up claim.
    key = recover_key(kept, estimate.length, model) if estimate.confident else b""
    padding_key = key_from_padding(image)
    finding = DiskFinding(estimate.length, estimate.confident, key, padding_key)
    return finding, min(estimate.distances)


def _show_wire(crib: CribFinding, columns: ColumnFinding, count: int) -> None:
    """Prints what the crib drag and the column solve produced, unjudged."""
    best = crib.placements[0]
    score = "not text" if best.score == float("-inf") else f"{best.score:.2f}"
    write_line(f"Attacking {count} one-time-pad messages, no key")
    write_line("Crib drag on the first two messages, best placement:")
    labelled("phrase", repr(as_text(best.crib)), width=12)
    labelled("offset", str(best.offset), width=12)
    labelled("score", score, width=12)
    labelled("revealed", repr(as_text(best.revealed)), width=12)
    write_line("Column solve, its guess for the first message:")
    labelled("message 1", preview(as_text(columns.plaintexts[0])), width=12)
    write_line(
        "Run the same two attacks against a restarted pad (`make restart`, "
        "then `make break-cribdrag` and `make break-restart`) and compare."
    )


def _show_disk(disk: DiskFinding, lowest: float) -> None:
    """Prints what the two disk attacks made of the one-time-pad image."""
    verdict = "a length stands out" if disk.confident else "no key length stands out"
    write_line(
        f"Disk image: {verdict}; the smallest distance is {lowest:.3f} "
        f"bits per byte, against {_RANDOM_DISTANCE} expected of random bytes."
    )
    if disk.padding_key is None:
        write_line("Disk image: the last sector has no short period.")


def _show_decoy(finding: ControlFinding) -> None:
    """Prints the decoy message, its key, and why the key proves nothing."""
    write_line("A decoy: a key that makes the first captured message say this:")
    labelled("decoy", preview(as_text(finding.decoy)), width=12)
    labelled("key k'", preview(hex_key(finding.decoy_key)), width=12)
    write_line(
        "c XOR k' is exactly that message, so the ciphertext is consistent "
        "with every message of its length."
    )


def _show_summary(disk: DiskFinding) -> None:
    """Names the checks that came out empty and those that did not, then closes."""
    # Only these two verdicts come from Eve's own results.
    checks = (
        ("key length not confident", "a confident key length", not disk.confident),
        (
            "no short period in the last sector",
            "a short period in the last sector",
            disk.padding_key is None,
        ),
    )
    empty = [empty for empty, _, is_empty in checks if is_empty]
    found = [found for _, found, is_empty in checks if not is_empty]
    write_line(
        f"{len(empty)} of 2 checks Eve can evaluate came out empty"
        + (f": {'; '.join(empty)}." if empty else ".")
    )
    if found:
        write_line(f"{len(found)} did not come out empty: {'; '.join(found)}.")
    write_line(
        "The lab gave every message, and this image, pad bytes used nowhere "
        "else. What that does to these attacks is the subject of `make proof`."
    )
