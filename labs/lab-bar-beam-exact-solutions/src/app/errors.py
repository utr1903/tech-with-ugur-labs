"""Named failures raised by the lab, one subclass per part of the lecture.

Used by every step of the lecture, so a failure always has a plain name
and the one line a failed step prints says what went wrong.
"""

from __future__ import annotations


class LabError(Exception):
    """Base class for every failure the lab raises on purpose."""


class SettingsError(LabError):
    """An environment variable holds a value the lab cannot use."""


class CaseError(LabError):
    """A load case is unknown or not defined for the chosen theory."""


class TheoryError(LabError):
    """A theory was asked about a field it does not have."""


class SolveError(LabError):
    """Direct integration could not fix the constants from the supports."""


class CheckError(LabError):
    """A solution failed one of the independent checks."""


class ExportError(LabError):
    """The answer key cannot be written or does not match the solutions."""


class FigureError(LabError):
    """A figure has nothing to draw or cannot be written."""
