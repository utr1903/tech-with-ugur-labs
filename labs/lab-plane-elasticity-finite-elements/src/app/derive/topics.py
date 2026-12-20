"""The table of derivation topics, in lecture order, and the lookup by name."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import partial

from app.derive.equilibrium import derive_equilibrium
from app.derive.exact import derive_exact
from app.derive.gauss import derive_gauss_line
from app.derive.gauss_area import derive_gauss_square, derive_gauss_triangle
from app.derive.kinematics import derive_rigid_body, derive_strain
from app.derive.link import derive_part_1_link
from app.derive.loads import derive_body_load, derive_edge_load
from app.derive.locking import derive_locking
from app.derive.model import Derivation
from app.derive.plane import derive_plane_strain, derive_plane_stress
from app.derive.q4 import derive_mapping_q4
from app.derive.shape import derive_shape_q4, derive_shape_t3
from app.derive.t3 import derive_stiffness_t3
from app.derive.tensors import derive_elasticity, derive_voigt_energy
from app.derive.weak_form import derive_weak_form
from app.errors import TopicError

TOPICS: Mapping[str, Callable[[], Derivation]] = {
    "strain": derive_strain,
    "rigid-body": derive_rigid_body,
    "equilibrium": derive_equilibrium,
    "elasticity": derive_elasticity,
    "plane-stress": derive_plane_stress,
    "plane-strain": derive_plane_strain,
    "voigt-energy": derive_voigt_energy,
    "weak-form": derive_weak_form,
    "shape-t3": derive_shape_t3,
    "stiffness-t3": derive_stiffness_t3,
    "shape-q4": derive_shape_q4,
    "mapping-q4": derive_mapping_q4,
    "gauss-triangle-1": partial(derive_gauss_triangle, 1),
    "gauss-triangle-3": partial(derive_gauss_triangle, 3),
    "gauss-4": partial(derive_gauss_line, 4),
    "gauss-square": derive_gauss_square,
    "edge-load": derive_edge_load,
    "body-load": derive_body_load,
    "exact-patch": partial(derive_exact, "patch"),
    "exact-end-moment": partial(derive_exact, "cantilever-end-moment"),
    "exact-end-shear": partial(derive_exact, "cantilever-end-shear"),
    "locking": derive_locking,
    "part-1-link": derive_part_1_link,
}

FORMATS = ("text", "latex")


def topic_named(name: str) -> Callable[[], Derivation]:
    """The derivation called `name`; a TopicError lists the valid names."""
    if name not in TOPICS:
        raise TopicError(f"unknown topic {name!r}; valid topics: {', '.join(TOPICS)}")
    return TOPICS[name]
