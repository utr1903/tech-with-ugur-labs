"""`make verify` for step 4: each decrypted image next to the sealed folder.

Per image the generator Eve reached at byte 0 is compared with the disk
key under the same rules as on the wire (the secret-modulus LCG with its
g = gcd(Delta_0, mu), the LFSR exactly), and what she decrypted with the
folder the vault packed: the archive's SHA-256, its file names, and the
ustar magic of its first header.
"""

from __future__ import annotations

import hashlib

from app.attacks.disk_break import DiskFinding, ImageFinding, read_archive
from app.errors import VerificationError
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.keystream.generator import GeneratorKey
from app.verify.key_checks import NO_GENERATOR, lcg_checks, lfsr_checks, row
from app.verify.report import Check, TargetResult, stale_hint
from app.verify.truth import DiskTruth

# Hex digits of the archive's SHA-256 shown in a row; the whole is compared.
_SHOWN = 16

# Every row of the disk target is under this name.
_TARGET = "disk"


def _key_rows(
    label: str, truth: GeneratorKey, image: ImageFinding, span: int
) -> tuple[tuple[Check, ...], tuple[str, ...]]:
    """The rows comparing the generator at byte 0 with the image's key."""
    if isinstance(truth, LcgKey):
        # The disk LCG's modulus is secret, so g may be above 1.
        return lcg_checks(
            _TARGET, label, truth, image.key, multipliers=image.multipliers, span=span
        )
    if isinstance(truth, LfsrKey):
        return lfsr_checks(_TARGET, label, truth, image.key, span=span), ()
    raise VerificationError("a disk key is of the wrong family; run `make keys`")


def _content_rows(
    label: str, truth: DiskTruth, image: ImageFinding
) -> tuple[Check, ...]:
    """The archive's digest, its names and its magic against the folder."""
    digest = hashlib.sha256(truth.archive).hexdigest()
    seen = None if image.key is None else image.archive_sha256
    # The whole digest is compared; the row shows its first digits.
    sha = Check(
        _TARGET,
        f"{label}archive sha256",
        digest[:_SHOWN],
        NO_GENERATOR if seen is None else seen[:_SHOWN],
        seen == digest,
    )
    # Names are shown as a count: they came out of decrypted bytes.
    expected = f"{len(truth.names)} names"
    if image.key is None:
        names = row(_TARGET, f"{label}file names", expected, None)
    elif image.files == truth.names:
        names = row(_TARGET, f"{label}file names", expected, expected)
    else:
        known = sum(name in truth.names for name in image.files)
        text = f"{len(image.files)} names, {known} of them the folder's"
        names = row(_TARGET, f"{label}file names", expected, text)
    # What the true archive holds at bytes 257..262, read with the same
    # function Eve's break uses on her decryption, not assumed.
    holds = "yes" if read_archive(truth.archive)[1] else "no"
    magic = None if image.key is None else ("yes" if image.magic_ok else "no")
    return sha, names, row(_TARGET, f"{label}ustar magic", holds, magic)


def disk_result(truth: DiskTruth, found: DiskFinding) -> TargetResult:
    """Every row of both images, LCG first, with a hint if nothing matches."""
    checks: list[Check] = []
    notes: list[str] = []
    for family, key, image in (
        ("lcg", truth.lcg, found.lcg),
        ("lfsr", truth.lfsr, found.lfsr),
    ):
        label = f"{family} image: "
        # The keystream over the whole image: bytes 0 .. len(archive) - 1.
        rows, said = _key_rows(label, key, image, len(truth.archive))
        checks += [*rows, *_content_rows(label, truth, image)]
        notes += said
    # Not one row matches: the finding was left before the last draw.
    if all(not check.passed for check in checks):
        notes.append(stale_hint(_TARGET, "seal"))
    return TargetResult(_TARGET, tuple(checks), tuple(notes), ran=True)
