"""`make verify`: everything the verifier may look at, loaded on demand.

The verifier is the one role that sees both the truth (keys, sent
messages, the sample folder) and Eve's side (the capture, the images,
her findings). Loading is lazy so a step that has not run yet fails
only the checks that need it.
"""

from __future__ import annotations

from functools import cached_property

from app.attacks.findings import Finding, read_finding
from app.keys.generate import KeySet
from app.keys.store import Sent, load_keys, load_sent
from app.logging_setup import Logger
from app.net.capture import read_capture
from app.settings import Settings
from app.stats.english import English, load_english
from app.vault.archive import pack_folder
from app.vault.images import read_image


class Evidence:
    """The truth and Eve's findings for the current session."""

    def __init__(self, settings: Settings, log: Logger) -> None:
        """Remembers where to look; nothing is read yet."""
        self._settings = settings
        self._log = log

    @cached_property
    def keys(self) -> KeySet:
        """The session's true keys."""
        return load_keys(self._settings.keys_dir, log=self._log)

    @cached_property
    def archive(self) -> bytes:
        """The sample folder packed exactly as the vault packed it."""
        return pack_folder(self._settings.sample_dir, log=self._log)

    @cached_property
    def english(self) -> English:
        """The English model, built from the public statistics corpus."""
        return load_english(self._settings.statistics_file, log=self._log)

    def sent(self, cipher: str) -> Sent:
        """What alice sent under `cipher`, with its true key."""
        return load_sent(cipher, self._settings.keys_dir, log=self._log)

    def capture(self, cipher: str) -> tuple[str, ...]:
        """The ciphertexts the wire recorded for `cipher`."""
        return read_capture(self._settings.capture_dir, cipher)

    def finding(self, target: str) -> Finding:
        """Eve's finding for `target`."""
        return read_finding(target, self._settings.findings_dir, log=self._log)

    def image(self, cipher: str) -> bytes:
        """The sealed disk image of `cipher`."""
        return read_image(self._settings.disk_dir, cipher, log=self._log)
