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


class KeystreamExhaustedError(LabError):
    """A key's checked keystream is used up, so no more is sent under it."""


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
