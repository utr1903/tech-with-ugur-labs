"""Checks for the whole numeric solve against part 1's key."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.cases import CASE_NAMES, case_named
from app.errors import MeshError
from app.key import exact_n, exact_u
from app.logging_setup import Logger
from app.numeric.assembly import assemble
from app.numeric.cholesky import backward, factor, forward
from app.numeric.mesh import mesh_from_vertices
from app.numeric.quadrature import rule_for
from app.numeric.solve import solve_case
from app.numeric.supports import free_block, partition


def test_zero_unknowns(log: Logger) -> None:
    # Property: ramp, 1 linear element: d == [0, 0], R0 = q0 L/6, RL = q0 L/3.
    case = case_named("bar-fixed-fixed-ramp")
    solution = solve_case(case, elements=1, order=1, log=log)
    q0 = case.load.coefficients[1] * case.length
    assert list(solution.displacements) == [0.0, 0.0]
    assert solution.factor.shape == (0, 0)
    assert abs(solution.reactions["R0"] - q0 * case.length / 6) < 1e-9
    assert abs(solution.reactions["RL"] - q0 * case.length / 3) < 1e-9


@pytest.mark.parametrize("order", [1, 2])
@pytest.mark.parametrize("name", CASE_NAMES)
def test_reactions_follow_part_1_signs(name: str, order: int, log: Logger) -> None:
    # Property: every case, 4 elements, both orders: R0 == key N(0); RL == -key N(L).
    case = case_named(name)
    solution = solve_case(case, elements=4, order=order, log=log)
    n = exact_n(case)
    assert solution.reactions["R0"] == pytest.approx(n(0.0), rel=1e-9)
    if case.fixed_right:
        assert solution.reactions["RL"] == pytest.approx(-n(case.length), rel=1e-9)
    else:
        assert "RL" not in solution.reactions


def test_non_uniform_mesh_nodes_exact() -> None:
    # Property: own weight on vertices (0, 0.1, 0.45, 1): nodal u = key, 1e-12 rel.
    case = case_named("bar-own-weight")
    mesh = mesh_from_vertices([0.0, 0.1, 0.45, 1.0], 1)
    k, f = assemble(mesh, case, rule_for(1, case.stiffness, case.load))
    part = partition(mesh, case)
    kf, ff = free_block(k, f, part)
    c = factor(kf)
    d = backward(c, forward(c, ff))
    u = exact_u(case)
    for index, node in zip(part.free, d, strict=True):
        assert node == pytest.approx(u(float(mesh.nodes[index])), rel=1e-12)


@pytest.mark.parametrize(
    ("elements", "order"), [(0, 1), (-3, 1), (1025, 1), (4, 3), (4, 0)]
)
def test_solve_case_refuses_bad_sizes(elements: int, order: int, log: Logger) -> None:
    # Property: elements outside 1..1024 and orders other than 1, 2 raise MeshError.
    with pytest.raises(MeshError):
        solve_case(
            case_named("bar-own-weight"), elements=elements, order=order, log=log
        )


def test_no_linalg_outside_crosscheck() -> None:
    # Property: only crosscheck.py uses linalg, @, dot, sum, einsum, outer, trace.
    banned = re.compile(
        r"linalg|np\.dot|np\.sum|np\.einsum|np\.outer|np\.trace|\.sum\(| @ "
    )
    for path in Path(__file__).parent.glob("*.py"):
        if path.name.endswith("_test.py") or path.name == "crosscheck.py":
            continue
        for number, line in enumerate(path.read_text().splitlines(), start=1):
            code = line.split("#")[0]
            assert not banned.search(code), f"{path.name}:{number}: {line}"
