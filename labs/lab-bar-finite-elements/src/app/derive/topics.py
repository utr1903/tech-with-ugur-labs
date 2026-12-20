"""The table of derivation topics, in lecture order, and the lookup by name."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import partial

from app.derive.element import derive_load, derive_stiffness, derive_stiffness_taper
from app.derive.energy import derive_potential_energy
from app.derive.gauss import derive_gauss
from app.derive.mapping import derive_mapping
from app.derive.model import Derivation
from app.derive.shape import derive_shape
from app.derive.unit_force import derive_unit_force_response
from app.derive.weak_form import derive_weak_form
from app.errors import TopicError

TOPICS: Mapping[str, Callable[[], Derivation]] = {
    "weak-form": derive_weak_form,
    "potential-energy": derive_potential_energy,
    "shape-linear": partial(derive_shape, 1),
    "shape-quadratic": partial(derive_shape, 2),
    "mapping": derive_mapping,
    "stiffness-linear": partial(derive_stiffness, 1),
    "stiffness-quadratic": partial(derive_stiffness, 2),
    "stiffness-taper": derive_stiffness_taper,
    "load-linear": partial(derive_load, 1),
    "load-quadratic": partial(derive_load, 2),
    "gauss-1": partial(derive_gauss, 1),
    "gauss-2": partial(derive_gauss, 2),
    "gauss-3": partial(derive_gauss, 3),
    "unit-force-response": derive_unit_force_response,
}

FORMATS = ("text", "latex")


def topic_named(name: str) -> Callable[[], Derivation]:
    """The derivation called `name`; a TopicError lists the valid names."""
    if name not in TOPICS:
        raise TopicError(f"unknown topic {name!r}; valid topics: {', '.join(TOPICS)}")
    return TOPICS[name]
