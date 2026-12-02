"""The app's exception hierarchy. Every deliberate failure is one of these."""

from __future__ import annotations


class LabError(Exception):
    """Base class for every failure this app raises on purpose."""


class ConfigError(LabError):
    """An environment setting is missing or invalid."""


class GuardError(LabError):
    """A URL was refused because it could reach somewhere it must not."""


class FetchError(LabError):
    """A page could not be fetched or was unusable."""


class SearchError(LabError):
    """The search backend returned nothing usable."""
