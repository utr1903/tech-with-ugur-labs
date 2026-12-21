"""Checks for the three cases and the mesh option."""

from __future__ import annotations

import pytest

from app.cases import (
    CASE_NAMES,
    DEFAULT_MESH,
    MAX_UNKNOWNS,
    build_problem,
    parse_mesh,
)
from app.errors import CaseError


def test_parse_mesh_accepts_nx_by_nz() -> None:
    # Property: "<nx>x<nz>" gives the two positive integers.
    assert parse_mesh("20x2") == (20, 2)


@pytest.mark.parametrize("text", ["0x4", "4", "axb", "4x", "x4", "-1x4", "4x4x4", ""])
def test_parse_mesh_refuses_malformed_text(text: str) -> None:
    # Property: anything else is a CaseError naming the form NXxNZ.
    with pytest.raises(CaseError, match="NXxNZ"):
        parse_mesh(text)


def test_build_problem_refuses_unknown_values() -> None:
    # Property: unknown case or element, a mesh for the patch, an over-cap mesh.
    with pytest.raises(CaseError, match="patch"):
        build_problem("plate", "q4", None)
    with pytest.raises(CaseError, match="q4"):
        build_problem("patch", "q8", None)
    with pytest.raises(CaseError, match="fixed"):
        build_problem("patch", "q4", (4, 4))
    with pytest.raises(CaseError, match=str(MAX_UNKNOWNS)):
        build_problem("cantilever-end-shear", "q4", (40, 40))


def test_default_meshes_and_supports() -> None:
    # Property: cantilevers hold 3 zero dofs, the patch 8 non-zero ones.
    for name in CASE_NAMES:
        problem = build_problem(name, "q4", None)
        if name == "patch":
            assert len(problem.prescribed) == 8
            assert not problem.tractions
        else:
            nx, nz = DEFAULT_MESH[name]
            assert len(problem.mesh.nodes) == (nx + 1) * (nz + 1)
            assert sorted(problem.prescribed.values()) == [0.0, 0.0, 0.0]
            assert {t.side for t in problem.tractions} == {"root", "tip"}
