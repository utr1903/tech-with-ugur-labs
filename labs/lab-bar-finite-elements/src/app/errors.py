"""Named failures raised by the lab, one subclass per kind of failure.

Used by every step of the lecture, so a failure always has a plain name
and the one line a failed step prints says what went wrong.
"""

from __future__ import annotations


class LabError(Exception):
    """Base class for every failure the lab raises on purpose."""


class SettingsError(LabError):
    """An environment variable holds a value the lab cannot use."""


class CaseError(LabError):
    """A load case or an option of a solve is unknown or out of range."""


class MeshError(LabError):
    """A mesh has no elements, repeated nodes or nodes out of order."""


class QuadratureError(LabError):
    """A Gauss rule was asked for a number of points the lab does not have."""


class NotPositiveDefiniteError(LabError):
    """The Cholesky factorisation met a pivot that is zero to rounding or negative."""

    def __init__(self, column: int) -> None:
        """Names the 1-based `column` whose pivot was not positive enough."""
        super().__init__(
            f"the matrix is not positive definite: the pivot in column {column} "
            "is zero to rounding or negative (<= 1e-12 K_jj)"
        )
        self.column = column


class TopicError(LabError):
    """A derivation topic is unknown or has no such output format."""


class CheckError(LabError):
    """A check could not be run on the solution it was given."""


class FigureError(LabError):
    """A figure has nothing to draw or cannot be written."""
