"""Step 4 of the lecture: what `make break-disk` shows about one image.

The pieces of the printout, in order: the image and the public fact Eve
relies on, the generator solved at the tail (in `break_disk_solved`), the
walk backwards with a few sample sectors, and what the decrypted archive
says about itself.
"""

from __future__ import annotations

from app.attacks.disk_break import ImageFinding
from app.attacks.disk_solve import TailSolve
from app.commands.break_wire import hex_lines
from app.commands.render import as_text, labelled, preview
from app.generators.lcg import LcgKey
from app.output import write_line
from app.tuning import ZERO_TAIL_BYTES
from app.vault.sectors import SECTOR

# Bytes of the tail printed as a sample of the keystream read there.
_TAIL_PREVIEW = 32

# The step back in plain text, as the lecture writes it.
_REVERSE = {
    "lcg": "rho_i = alpha^-1 * (rho_{i+1} - beta) mod mu, one step per word",
    "lfsr": (
        "sigma_i = sigma_{i+L} XOR (XOR over j = 1..L-1 of tau_j * "
        "sigma_{i+L-j}), one step per bit"
    ),
}


def show_public_fact(name: str, image: bytes, tail: bytes) -> None:
    """Writes the image's size, the public fact and the first tail bytes."""
    write_line(
        f"Image {name}: {len(image)} bytes, {len(image) // SECTOR} sectors "
        f"of {SECTOR} bytes"
    )
    write_line(
        "Public fact: a tar archive ends in at least two blocks of 512 zero "
        f"bytes, so the last {ZERO_TAIL_BYTES} bytes of the image, bytes "
        f"{len(image) - ZERO_TAIL_BYTES} to {len(image) - 1}, are c = 0 XOR z: "
        "keystream itself"
    )
    write_line(f"  the first {_TAIL_PREVIEW} of them:")
    hex_lines(tail[:_TAIL_PREVIEW])


def _samples(plain: bytes, end: int) -> list[int]:
    """Picks the sectors shown: the first one reached, the last with data, sector 0."""
    reached = end // SECTOR - 1
    # The highest sector in front of the tail that is not all zeros.
    data = next(
        (
            s
            for s in range(reached, -1, -1)
            if any(plain[s * SECTOR : (s + 1) * SECTOR])
        ),
        0,
    )
    return sorted({reached, data, 0}, reverse=True)


def show_backwards(solved: TailSolve, plain: bytes, finding: ImageFinding) -> None:
    """Writes the walk back: the step, three sample sectors, the state reached."""
    end = solved.offset
    write_line(
        f"Running the generator backwards from sector {end // SECTOR - 1} to sector 0"
    )
    labelled("step", _REVERSE[solved.family], width=6)
    for sector in _samples(plain, end):
        text = as_text(plain[sector * SECTOR : (sector + 1) * SECTOR])
        labelled(f"sector {sector}", preview(text), width=11)
    key = finding.key
    if key is None:
        return
    # The state after the last step back is the key's own start.
    if isinstance(key, LcgKey):
        labelled("rho_0", f"{key.start}, {end // 4} steps back from the tail")
    else:
        labelled(
            "state",
            f"0x{key.state:0{(key.length + 3) // 4}x} (sigma_0 .. sigma_"
            f"{{L-1}}), {8 * end} steps back from the tail",
        )


def show_archive(finding: ImageFinding) -> None:
    """Writes the file names, the SHA-256 and the magic of the decrypted archive."""
    if finding.key is None:
        return
    # A name comes out of bytes Eve decrypted, so it is shown like the
    # sectors: each non-printable byte, an escape sequence's included, as
    # a dot, and nothing in it can steer the reader's terminal.
    shown = [as_text(name.encode("utf-8", "surrogateescape")) for name in finding.files]
    names = ", ".join(shown) if shown else "none read"
    labelled("files", f"{len(finding.files)}: {names}", width=8)
    labelled("sha256", finding.archive_sha256, width=8)
    write_line(
        "The first header's magic reads ustar: " + ("yes" if finding.magic_ok else "no")
    )
