"""Checks for the shape functions."""

from __future__ import annotations

import pytest

from app.errors import CaseError
from app.numeric.shape import Q4_NODES, shape_gradients, shape_values

T3_NODES = ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))
SAMPLES = ((0.1, 0.2), (0.3, 0.3), (0.0, 0.5), (0.7, 0.1))


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_partition_of_unity_and_kronecker(element: str) -> None:
    # Property: sum psi_a = 1 and sum d psi_a = 0 at sample points;
    # psi_a(node_b) = delta_ab.
    for xi in SAMPLES:
        assert abs(sum(shape_values(element, xi)) - 1) < 1e-14
        grads = shape_gradients(element, xi)
        for j in range(2):
            assert abs(sum(grads[a, j] for a in range(grads.shape[0]))) < 1e-14
    nodes = T3_NODES if element == "t3" else Q4_NODES
    for b, node in enumerate(nodes):
        values = shape_values(element, node)
        for a, value in enumerate(values):
            assert abs(value - (1.0 if a == b else 0.0)) < 1e-14


def test_q4_gradients_match_finite_differences() -> None:
    # Property: the Q4 reference gradient is the derivative of its shape values.
    xi, h = (0.2, -0.4), 1e-6
    grads = shape_gradients("q4", xi)
    up = shape_values("q4", (xi[0] + h, xi[1]))
    down = shape_values("q4", (xi[0] - h, xi[1]))
    for a in range(4):
        assert abs((up[a] - down[a]) / (2 * h) - grads[a, 0]) < 1e-8


def test_unknown_element_refused() -> None:
    # Property: an element name outside ELEMENTS raises CaseError.
    with pytest.raises(CaseError):
        shape_values("t6", (0.0, 0.0))
