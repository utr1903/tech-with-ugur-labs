"""The type of the helper that runs the whole program in command tests.

Lives apart from the fixtures so tests import a type from a plain
module rather than from a `conftest`.
"""

from __future__ import annotations

from collections.abc import Callable

# Called as `invoke(settings, "<command>", *args)`; returns the exit code.
type Invoke = Callable[..., int]
