"""`make verify`: what the verifier may read, and only the verifier.

The verifier is the one role that sees both sides: the true keys, how
many keystream bytes each wire key has used, alice's sent record and the
sample folder on one side, Eve's findings on the other. Each loader here
reads one target's share of the truth; a target whose break has not run
is never loaded at all.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.attacks.findings import finding_path, read_finding
from app.attacks.findings_codec import Finding, decode
from app.errors import VerificationError
from app.generators.hashctr import HashKey
from app.keys.store import Sent, load_key, load_sent, load_used, wire_key_name
from app.keystream.generator import GeneratorKey
from app.logging_setup import Logger
from app.settings import Settings
from app.vault.archive import pack_folder
from app.vault.images import IMAGE_KEYS, file_digests


@dataclass(frozen=True)
class WireTruth:
    """One wire session as alice knows it."""

    key: GeneratorKey
    used: int  # keystream bytes spent so far: the end of the last session
    sent: Sent


@dataclass(frozen=True)
class DiskTruth:
    """Both images of step 4 as the vault knows them."""

    lcg: GeneratorKey
    lfsr: GeneratorKey
    archive: bytes  # the sample folder, packed exactly as the vault packs it
    names: tuple[str, ...]  # the folder's file names, sorted


@dataclass(frozen=True)
class ControlTruth:
    """The hash-counter control's two keys, where its messages sat, its image size."""

    wire: HashKey
    disk: HashKey
    offsets: tuple[int, ...]  # keystream byte of each control message, as sent
    archive_bytes: int  # the sealed archive's length, which is the image's

    @property
    def messages(self) -> int:
        """How many messages alice sent in the control session."""
        return len(self.offsets)

    @property
    def secrets(self) -> tuple[bytes, ...]:
        """Both 32-byte secrets, wire first."""
        return (self.wire.secret, self.disk.secret)


def has_finding(target: str, settings: Settings) -> bool:
    """Tells whether Eve's break of `target` has left a findings file."""
    return finding_path(target, settings.findings_dir).is_file()


def load_found(target: str, settings: Settings, *, log: Logger) -> Finding:
    """Reads and decodes Eve's finding for `target`."""
    return decode(target, read_finding(target, settings.findings_dir, log=log))


def finding_text(target: str, settings: Settings) -> str:
    """The findings file of `target` as Eve wrote it, for a search of its text."""
    path = finding_path(target, settings.findings_dir)
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise VerificationError(
            f"cannot read {path.name}; run `make break-{target}` again"
        ) from err


def load_wire(session: str, settings: Settings, *, log: Logger) -> WireTruth:
    """The key, used offset and sent record of one wire session."""
    name = wire_key_name(session)
    return WireTruth(
        key=load_key(name, settings.keys_dir, log=log),
        used=load_used(name, settings.keys_dir, log=log),
        sent=load_sent(session, settings.keys_dir, log=log),
    )


def load_disk(settings: Settings, *, log: Logger) -> DiskTruth:
    """Both disk keys and the sample folder as the vault sealed it."""
    # The same packing the vault uses, so the archive is byte for byte the
    # one under each image's keystream.
    archive = pack_folder(settings.sample_dir, log=log)
    return DiskTruth(
        lcg=load_key(IMAGE_KEYS["lcg"], settings.keys_dir, log=log),
        lfsr=load_key(IMAGE_KEYS["lfsr"], settings.keys_dir, log=log),
        archive=archive,
        names=tuple(sorted(file_digests(settings.sample_dir))),
    )


def _hash_key(name: str, settings: Settings, log: Logger) -> HashKey:
    """One control key, which must be a hash-counter key."""
    key = load_key(name, settings.keys_dir, log=log)
    # Anything else means the key store was not written by `make keys`.
    if not isinstance(key, HashKey):
        raise VerificationError(f"the {name} key is not a hash-counter key")
    return key


def load_control(settings: Settings, *, log: Logger) -> ControlTruth:
    """The control's keys, the offsets of its messages and its archive's length."""
    return ControlTruth(
        wire=_hash_key(wire_key_name("control"), settings, log),
        disk=_hash_key(IMAGE_KEYS["control"], settings, log),
        # Where each header's keystream sits: the held-out bits of the wire.
        offsets=load_sent("control", settings.keys_dir, log=log).offsets,
        # The same packing the vault sealed, so the tail sits where Eve read it.
        archive_bytes=len(pack_folder(settings.sample_dir, log=log)),
    )
