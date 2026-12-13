"""`make verify`: everything the verifier may look at, loaded on demand.

The verifier is the one role that sees both the truth (pads, the short
key, sent messages, the sample folder and the added note) and Eve's
side (the capture, the images, her findings). Loading is lazy, and each
input is read at most once, so a step that has not run yet fails only
the checks that need it.
"""

from __future__ import annotations

from functools import cache, cached_property

from app.attacks.findings import read_finding
from app.commands.disk_plan import ADDITION, archives
from app.errors import VerificationError
from app.keys.scenario import Scenario
from app.keys.store import Sent, load_pad, load_scenario, load_sent, load_used
from app.logging_setup import Logger
from app.net.capture import Captured, read_capture
from app.settings import Settings
from app.stats.english import English, load_english
from app.vault.images import read_image


class Evidence:
    """The truth and Eve's findings for the current session."""

    def __init__(self, settings: Settings, log: Logger) -> None:
        """Remembers where to look; nothing is read yet."""
        self._settings = settings
        self._log = log
        # Per-instance caches: the same pad or capture feeds several checks.
        self.pad = cache(self._pad)
        self.sent = cache(self._sent)
        self.capture = cache(self._capture)
        self.image = cache(self._image)
        self.archives = cache(self._archives)

    @cached_property
    def scenario(self) -> Scenario:
        """The scenario's public choices: the seed and the key length L."""
        return load_scenario(self._settings.keys_dir, log=self._log)

    @cached_property
    def english(self) -> English:
        """The English model, built from the public statistics corpus."""
        return load_english(self._settings.statistics_file, log=self._log)

    @cached_property
    def used(self) -> int:
        """How many bytes of the strict wire pad alice marked as spent."""
        return load_used(self._settings.keys_dir)

    @cached_property
    def addition(self) -> bytes:
        """The bytes of the note added before the second snapshot."""
        # The same folder the vault read it from, mounted read-only here.
        path = self._settings.sample_addition_dir / ADDITION
        try:
            return path.read_bytes()
        except OSError as err:
            raise VerificationError(f"cannot read {path}: {err.strerror}") from err

    def _pad(self, name: str) -> bytes:
        """One pad, or the short key, from the key store."""
        return load_pad(name, self._settings.keys_dir, log=self._log)

    def _sent(self, session: str) -> Sent:
        """What alice sent in `session`."""
        return load_sent(session, self._settings.keys_dir, log=self._log)

    def _capture(self, session: str) -> tuple[Captured, ...]:
        """What the wire recorded for `session`."""
        return read_capture(self._settings.capture_dir, session)

    def _image(self, name: str) -> bytes:
        """The sealed disk image called `name`."""
        return read_image(self._settings.disk_dir, name, log=self._log)

    def _archives(self, target: str) -> dict[str, bytes]:
        """The plaintext archives of `target`, packed exactly as the vault did."""
        return archives(target, self._settings, self._log)

    def finding[T](self, target: str, kind: type[T]) -> T:
        """Eve's finding for `target`, which must be of `kind`."""
        found = read_finding(target, self._settings.findings_dir, log=self._log)
        # Each target decodes to one kind; anything else is a damaged file.
        if not isinstance(found, kind):
            raise VerificationError(
                f"the {target} finding has the wrong shape, "
                f"run `make break-{target}` again"
            )
        return found
