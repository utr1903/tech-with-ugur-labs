"""Named failures raised by the lab, one subclass per part of the lecture.

Used by every step of the lecture, so a failure always has a plain name
and the one line a failed step prints says what went wrong.
"""

from __future__ import annotations


class LabError(Exception):
    """Base class for every failure the lab raises on purpose."""


class SettingsError(LabError):
    """An environment variable holds a value the lab cannot use."""


class CipherError(LabError):
    """A key or symbol is outside what the cipher is defined over."""


class FrameError(LabError):
    """A message on the network channel is malformed or truncated."""


class VaultError(LabError):
    """The disk vault is missing, damaged or cannot be unlocked."""


class AttackError(LabError):
    """An attack was given input it cannot work with."""


class KeyStoreError(LabError):
    """A key file is missing or does not hold a valid key."""


class VerificationError(LabError):
    """A recovered result did not match what it claims to recover."""


class ReportError(LabError):
    """The report has nothing to draw or cannot be written."""


class PadExhaustedError(LabError):
    """A pad has fewer unused bytes left than a message needs."""

    def __init__(self, needed: int, left: int) -> None:
        """Remembers how many bytes were asked for and how many remain."""
        # Both numbers go in the message so the reader sees the shortfall.
        super().__init__(
            f"the message needs {needed} bytes of pad but only {left} are left"
        )
        self.needed = needed
        self.left = left
