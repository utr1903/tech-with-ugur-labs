"""Steps 4 and 5 of the lecture, `make break-snapshot` and `make break-disk`.

Eve attacks the stolen disk images. She reads only the images (the
format, sector size and image names, is public; the key is not) and the
public statistics of English: no key, no sample folder, no seed.
"""

from __future__ import annotations

from app.attacks.distinct import distinct_sectors, whole_sectors
from app.attacks.findings import DiskFinding, write_finding
from app.attacks.hamming_length import KeyLengthEstimate, estimate_key_length
from app.attacks.key_bytes import recover_key
from app.attacks.snapshot_diff import SnapshotFinding, diff_snapshots
from app.attacks.zero_padding import key_from_padding
from app.commands.render import as_text, hex_key, labelled, preview, table
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.stats.english import load_english
from app.vault.images import read_image
from app.vault.sectors import SECTOR
from app.xor.core import xor_cycle

# How many of the smallest distances the reader sees.
_SHOWN = 10
# A prose sector has at most this share of bytes that are not text.
_PROSE_SHARE = 0.9
# Bytes a text sector may hold besides printable ASCII.
_WHITESPACE = b"\n\r\t"


def break_snapshot_target(settings: Settings, log: Logger) -> None:
    """Reads the file added between two snapshots and saves what she found."""
    first = read_image(settings.disk_dir, "snapshot-1", log=log)
    second = read_image(settings.disk_dir, "snapshot-2", log=log)
    finding = diff_snapshots(first, second)
    # Leave the finding behind first, so it exists even if output is cut.
    write_finding("snapshot", finding, settings.findings_dir, log=log)
    write_line(
        f"XORing two snapshots of {len(first)} and {len(second)} bytes "
        "sealed under one pad (c_1 XOR c_2 = m_1 XOR m_2), no key"
    )
    _show_snapshot(finding)


def _show_snapshot(finding: SnapshotFinding) -> None:
    """Prints the changed sectors, the file name and size, and the note."""
    # Sector numbers count from 0, as everywhere in the lab, so say so.
    write_line("Sector numbers count from 0.")
    labelled("changed", ", ".join(map(str, finding.changed_sectors)), width=12)
    # The name came out of attacker-readable bytes: show it like any recovered text.
    labelled("file name", as_text(finding.name.encode()), width=12)
    labelled("file size", f"{len(finding.content)} bytes", width=12)
    write_line("  content:")
    # Show line breaks as they are, but make every other control byte a dot.
    for line in finding.content.rstrip(b"\n").split(b"\n"):
        write_line("    " + as_text(line))


def _ranked(estimate: KeyLengthEstimate) -> list[tuple[int, float]]:
    """Returns the ten smallest distances as (shift, bits per byte), by distance."""
    pairs = sorted(enumerate(estimate.distances, start=1), key=lambda p: (p[1], p[0]))
    shown = pairs[:_SHOWN]
    # The chosen length must always be on the table, even if ties crowd it out.
    if all(shift != estimate.length for shift, _ in shown):
        shown[-1] = (estimate.length, estimate.distances[estimate.length - 1])
    return sorted(shown, key=lambda p: (p[1], p[0]))


def _unsealed_prose(sectors: tuple[bytes, ...], key: bytes) -> str:
    """Opens the first sector that reads as text, or says there is none."""
    for sector in sectors:
        plain = xor_cycle(sector, key)
        text = sum(0x20 <= b < 0x7F or b in _WHITESPACE for b in plain)
        if text >= _PROSE_SHARE * len(plain):
            return preview(as_text(plain))
    return "no sector reads as text"


def break_disk_target(settings: Settings, log: Logger) -> None:
    """Finds the repeating key two independent ways and saves both."""
    image = read_image(settings.disk_dir, "repeat", log=log)
    english = load_english(settings.statistics_file, log=log)
    total = len(whole_sectors(image))
    # Route one sees only what is left once repeated sectors are dropped.
    kept = distinct_sectors(image)
    estimate = estimate_key_length(kept)
    key = recover_key(kept, estimate.length, english.bytes_model)
    # Route two reads the last sector and uses no statistics at all.
    padding_key = key_from_padding(image)
    write_finding(
        "disk",
        DiskFinding(estimate.length, estimate.confident, key, padding_key),
        settings.findings_dir,
        log=log,
    )
    write_line(
        f"The image has {total} sectors of {SECTOR} bytes; {total - len(kept)} "
        "were dropped because their ciphertext repeats."
    )
    write_line("Bits per byte between the image and itself moved by a shift:")
    table(
        ["shift", "bits per byte", ""],
        [
            [str(s), f"{d:.3f}", "<- key length" if s == estimate.length else ""]
            for s, d in _ranked(estimate)
        ],
    )
    verdict = "confident" if estimate.confident else "not confident"
    write_line(f"Key length {estimate.length} ({verdict}).")
    _show_keys(key, padding_key)
    labelled("unsealed", _unsealed_prose(kept, key), width=12)


def _show_keys(key: bytes, padding_key: bytes | None) -> None:
    """Prints the two keys one under the other and whether they agree."""
    labelled("statistics", hex_key(key), width=12)
    if padding_key is None:
        labelled("padding", "the last sector shows no short repeat", width=12)
        write_line("The two routes do not agree: there is no padding key.")
        return
    labelled("padding", hex_key(padding_key), width=12)
    write_line(
        "The two routes agree."
        if padding_key == key
        else "The two routes do not agree."
    )
