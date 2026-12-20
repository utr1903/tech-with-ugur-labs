"""Exact solutions of the lab's three plane problems, by case name.

Each module needs only the standard library. Used by the lecture step that
holds the finite element answer against the exact field.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import ModuleType

from plane_key import cantilever_end_moment, cantilever_end_shear, patch

SOLUTIONS: Mapping[str, ModuleType] = {
    "patch": patch,
    "cantilever-end-moment": cantilever_end_moment,
    "cantilever-end-shear": cantilever_end_shear,
}
