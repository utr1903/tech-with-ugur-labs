"""Checks for the shape functions."""

from __future__ import annotations

import pytest

from app.errors import MeshError
from app.numeric.shape import shape_slopes, shape_values


@pytest.mark.parametrize("order", [1, 2])
def test_shape_functions_partition_of_unity(order: int) -> None:
    # Property: the shape functions sum to 1 and their slopes to 0.
    for xi in (-1.0, -0.4, 0.0, 0.7, 1.0):
        assert sum(shape_values(order, xi)) == pytest.approx(1.0, abs=1e-15)
        assert sum(shape_slopes(order, xi)) == pytest.approx(0.0, abs=1e-15)


@pytest.mark.parametrize("order", [1, 2])
def test_each_function_is_one_at_its_own_node(order: int) -> None:
    # Property: psi_a(xi_b) = 1 for a = b and 0 otherwise, nodes equally spaced.
    for b in range(order + 1):
        values = shape_values(order, -1 + 2 * b / order)
        for a, value in enumerate(values):
            assert value == pytest.approx(1.0 if a == b else 0.0, abs=1e-15)


def test_degree_three_is_refused() -> None:
    # Property: only degrees 1 and 2 exist.
    with pytest.raises(MeshError):
        shape_values(3, 0.0)
    with pytest.raises(MeshError):
        shape_slopes(0, 0.0)
