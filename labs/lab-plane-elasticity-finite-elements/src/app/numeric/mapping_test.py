"""Checks for the Jacobian mapping."""

from __future__ import annotations

import numpy as np
import pytest

from app.errors import MeshError
from app.numeric.mapping import determinant, inverse, jacobian, physical_gradients
from app.numeric.shape import shape_gradients, shape_values

DISTORTED = np.array([[0.0, 0.0], [2.0, 0.1], [2.3, 1.5], [-0.2, 1.1]])


def test_jacobian_of_a_rectangle() -> None:
    # Property: a 2 x 1 rectangle has J = diag(1, 0.5) and det J = A / 4.
    coords = np.array([[0.0, 0.0], [2.0, 0.0], [2.0, 1.0], [0.0, 1.0]])
    j = jacobian(coords, shape_gradients("q4", (0.3, -0.2)))
    assert np.allclose(j, [[1.0, 0.0], [0.0, 0.5]])
    assert abs(determinant(j) - 0.5) < 1e-14


def test_inverse_times_jacobian_is_identity() -> None:
    # Property: J^-1 J = 1 to 1e-14 on a distorted Q4.
    j = jacobian(DISTORTED, shape_gradients("q4", (0.3, -0.2)))
    assert np.allclose(inverse(j) @ j, np.eye(2), atol=1e-14)


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_physical_gradients_reproduce_a_linear_field(element: str) -> None:
    # Property: for u = 2x + 3z the nodal interpolant has gradient (2, 3) at any point.
    coords = DISTORTED[:3] if element == "t3" else DISTORTED
    xi = (0.2, 0.3)
    grads, det = physical_gradients(coords, element, xi)
    assert det > 0
    for i, expected in enumerate((2.0, 3.0)):
        total = sum(
            (2 * coords[a, 0] + 3 * coords[a, 1]) * grads[a, i]
            for a in range(coords.shape[0])
        )
        assert abs(total - expected) < 1e-12
    x = sum(c * p for c, p in zip(coords[:, 0], shape_values(element, xi), strict=True))
    assert np.isfinite(x)


def test_bad_q4_refused() -> None:
    # Property: reversed (x, z) order or a re-entrant corner raises MeshError naming
    # the element and det J.
    reversed_nodes = DISTORTED[::-1].copy()
    with pytest.raises(MeshError, match=r"element 7: det J = .* <= 0"):
        physical_gradients(reversed_nodes, "q4", (0.0, 0.0), element_index=7)
    reentrant = np.array([[0.0, 0.0], [2.0, 0.0], [0.05, 0.05], [0.0, 2.0]])
    with pytest.raises(MeshError, match="element 3"):
        physical_gradients(reentrant, "q4", (0.577, 0.577), element_index=3)
