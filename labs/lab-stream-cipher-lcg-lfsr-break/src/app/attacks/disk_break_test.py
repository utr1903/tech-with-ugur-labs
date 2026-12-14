"""Checks for reading a sealed disk image from its last sector to its first."""

from __future__ import annotations

import gzip
import hashlib
import random
from collections.abc import Callable
from math import gcd
from pathlib import Path

import pytest

from app.attacks import disk_break
from app.attacks.disk_break import (
    ImageFinding,
    break_image,
    read_archive,
    walk_back,
)
from app.attacks.disk_solve import solve_tail
from app.attacks.known import tail_keystream
from app.errors import AttackError
from app.generators import lcg, lfsr
from app.generators.hashctr import HashKey
from app.generators.lcg import LcgKey, lcg_bytes, lcg_words
from app.generators.lfsr import LfsrKey, lfsr_bits
from app.keys.conftest import make_entropy
from app.keys.draw import draw_lcg_secret, draw_lfsr
from app.keystream import generator
from app.logging_setup import Logger
from app.tuning import LFSR_LENGTHS, ZERO_TAIL_BYTES
from app.vault.archive import pack_folder
from app.vault.images import file_digests
from app.vault.sectors import SECTOR, apply_keystream


def _secret_keys() -> list[LcgKey]:
    """Four secret-modulus keys drawn by Alice's rule from fixed labels."""
    return [draw_lcg_secret(make_entropy(f"disk-lcg-{i}")) for i in range(4)]


def _shared_factor_key() -> LcgKey:
    """A key whose differences share exactly the factor 6 with the modulus."""
    # mu = 6 * 357913943 lies between 2^31 and 2^32 and alpha = 48271 is
    # coprime to it; beta makes Delta_0 = rho_1 - rho_0 = 6 * 1000003.
    modulus, multiplier, start = 6 * 357_913_943, 48_271, 123_456_789
    increment = (start + 6 * 1_000_003 - multiplier * start) % modulus
    return LcgKey(multiplier, increment, modulus, start)


def _sealed(
    key: LcgKey | LfsrKey | HashKey, sample_folder: Path, log: Logger
) -> tuple[bytes, bytes]:
    """Returns (archive, image): the sample folder and its sealed image."""
    archive = pack_folder(sample_folder, log=log)
    return archive, apply_keystream(archive, key)


def _digest(data: bytes) -> str:
    """Returns the SHA-256 of `data` as hex."""
    return hashlib.sha256(data).hexdigest()


@pytest.mark.parametrize("length", LFSR_LENGTHS)
def test_an_lfsr_image_is_read_to_its_first_byte(
    length: int, sample_folder: Path, log: Logger
) -> None:
    # Property: for every register length the decrypted image is the
    # archive and the key reached at byte 0 is exactly Alice's.
    key = draw_lfsr(length, make_entropy(f"disk-lfsr-{length}"))
    archive, image = _sealed(key, sample_folder, log)
    finding = break_image(image, "lfsr").finding
    assert finding.key == key
    assert finding.multipliers == 1
    assert finding.archive_sha256 == _digest(archive)
    assert finding.files == tuple(sorted(file_digests(sample_folder)))
    assert finding.magic_ok


@pytest.mark.parametrize(
    "key", [*_secret_keys(), _shared_factor_key()], ids=lambda k: str(k.modulus)
)
def test_a_secret_modulus_image_is_read_to_its_first_byte(
    key: LcgKey, sample_folder: Path, log: Logger
) -> None:
    # Property: modulus and rho_0 are exact, alpha is one of the
    # multipliers that act alike (all of them, when gcd > 1), and the
    # decrypted image is the archive.
    archive, image = _sealed(key, sample_folder, log)
    finding = break_image(image, "lcg").finding
    found = finding.key
    assert isinstance(found, LcgKey)
    assert (found.modulus, found.start) == (key.modulus, key.start)
    assert lcg_bytes(found, 0, len(image)) == lcg_bytes(key, 0, len(image))
    tail_delta = lcg_words(key, len(image) // 4 - 256, 2)
    assert finding.multipliers == gcd(tail_delta[1] - tail_delta[0], key.modulus)
    assert finding.archive_sha256 == _digest(archive)
    assert finding.files == tuple(sorted(file_digests(sample_folder)))
    assert finding.magic_ok


def test_the_shared_factor_gives_several_multipliers(
    sample_folder: Path, log: Logger
) -> None:
    # Property: with gcd 6 six multipliers fit, and the image still opens.
    key = _shared_factor_key()
    archive, image = _sealed(key, sample_folder, log)
    finding = break_image(image, "lcg").finding
    assert finding.multipliers == 6
    assert finding.archive_sha256 == _digest(archive)


def _tail_key_lcg(key: LcgKey, image: bytes) -> LcgKey:
    """The true generator positioned at the tail: start = the state before it."""
    # Word q is rho_{q+1}, so the state before the tail's first word q is
    # rho_q, which is word q - 1.
    q = (len(image) - ZERO_TAIL_BYTES) // 4
    before = lcg_words(key, q - 1, 1)[0]
    return LcgKey(key.multiplier, key.increment, key.modulus, before)


def test_walking_back_from_the_true_lcg_tail_state_decrypts(
    sample_folder: Path, log: Logger
) -> None:
    # Property: given the state at the tail, the whole image decrypts.
    key = _secret_keys()[0]
    archive, image = _sealed(key, sample_folder, log)
    assert walk_back(image, _tail_key_lcg(key, image))[0] == archive


def test_walking_back_from_the_true_lfsr_tail_window_decrypts(
    sample_folder: Path, log: Logger
) -> None:
    # Property: given the window at the tail's first bit, the image decrypts.
    key = draw_lfsr(61, make_entropy("disk-window"))
    archive, image = _sealed(key, sample_folder, log)
    first_bit = 8 * (len(image) - ZERO_TAIL_BYTES)
    window = int("".join(map(str, lfsr_bits(key, first_bit, key.length))), 2)
    tail_key = LfsrKey(key.length, key.polynomial, window)
    assert walk_back(image, tail_key)[0] == archive


def _forbid(*names: tuple[object, str]) -> Callable[[pytest.MonkeyPatch], None]:
    """Returns a patcher that makes each named forward function raise."""

    def patch(monkeypatch: pytest.MonkeyPatch) -> None:
        """Replaces each function with one that fails the test."""

        def forward(*_: object, **__: object) -> None:
            """Stands in for a forward step, which must never run."""
            raise AssertionError("the generator was stepped forwards")

        for module, name in names:
            monkeypatch.setattr(module, name, forward)

    return patch


_FORWARD = _forbid(
    (lcg, "lcg_next"),
    (lcg, "lcg_words"),
    (lcg, "lcg_bytes"),
    (lfsr, "lfsr_next"),
    (lfsr, "lfsr_bytes"),
    (lfsr, "_bit_list"),
    (generator, "keystream"),
)


@pytest.mark.parametrize("family", ["lcg", "lfsr"])
def test_the_part_before_the_tail_is_reached_only_by_stepping_back(
    family: str,
    sample_folder: Path,
    log: Logger,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: with every forward step made to fail, the whole break
    # still decrypts the image, and it called the backward step exactly
    # once per word (LCG) or bit (LFSR) in front of the tail.
    key: LcgKey | LfsrKey
    key = _secret_keys()[1] if family == "lcg" else draw_lfsr(89, make_entropy("rev"))
    archive, image = _sealed(key, sample_folder, log)
    steps = (len(image) - ZERO_TAIL_BYTES) // 4 if family == "lcg" else None
    calls = 0
    name = "lcg_previous" if family == "lcg" else "lfsr_previous"
    real = getattr(disk_break, name)

    def counted(*args: int | LcgKey | LfsrKey) -> int:
        """Counts the backward steps, then takes them."""
        nonlocal calls
        calls += 1
        return int(real(*args))

    _FORWARD(monkeypatch)
    monkeypatch.setattr(disk_break, name, counted)
    finding = break_image(image, family).finding
    assert finding.archive_sha256 == _digest(archive)
    expected = steps if steps is not None else 8 * (len(image) - ZERO_TAIL_BYTES)
    assert calls == expected


@pytest.mark.parametrize("family", ["lcg", "lfsr"])
def test_a_hash_counter_image_gives_no_key(
    family: str, sample_folder: Path, log: Logger
) -> None:
    # Property: no generator is accepted, so nothing is decrypted or hashed.
    _, image = _sealed(HashKey(random.Random(5).randbytes(32)), sample_folder, log)
    assert break_image(image, family).finding == ImageFinding(
        family, None, 0, "", (), False
    )


def test_a_key_found_over_data_that_is_no_archive_gives_no_names() -> None:
    # Property: bytes that do not parse as a tar archive give no names and
    # no ustar magic, but the digest of what was decrypted is still stated.
    key = draw_lfsr(61, make_entropy("not-a-tar"))
    plain = random.Random(2).randbytes(60 * SECTOR - ZERO_TAIL_BYTES) + bytes(
        ZERO_TAIL_BYTES
    )
    finding = break_image(apply_keystream(plain, key), "lfsr").finding
    assert finding.key == key
    assert finding.archive_sha256 == _digest(plain)
    assert finding.files == () and not finding.magic_ok


def test_a_compressed_archive_is_not_unpacked(sample_folder: Path, log: Logger) -> None:
    # Property: only a plain tar is read; gzip bytes, which a decrypted
    # image could be made to hold, are never decompressed.
    archive = pack_folder(sample_folder, log=log)
    assert read_archive(archive)[0]
    assert read_archive(gzip.compress(archive, mtime=0)) == ((), False)


@pytest.mark.parametrize("size", [SECTOR, ZERO_TAIL_BYTES, 3 * SECTOR - 1])
def test_an_image_without_room_for_a_tail_or_sectors_is_refused(size: int) -> None:
    # Property: one reader line, not a solver error, for a bad image.
    with pytest.raises(AttackError, match="image is"):
        break_image(bytes(size), "lfsr")
    with pytest.raises(AttackError, match="image is"):
        tail_keystream(bytes(size))


def test_an_unknown_family_is_refused() -> None:
    # Property: Eve is told lcg or lfsr; anything else is a plain error.
    with pytest.raises(AttackError, match="family"):
        solve_tail(bytes(4 * SECTOR), "control")
