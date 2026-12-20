"""Checks for the split into free and fixed unknowns."""

from __future__ import annotations

import numpy as np

from app.cases import case_named
from app.numeric.mesh import uniform_mesh
from app.numeric.supports import Partition, free_block, partition


def test_partition_of_a_cantilever_and_of_a_fixed_fixed_bar() -> None:
    # Property: x = 0 is fixed in every case; the last node too when fixed_right.
    mesh = uniform_mesh(1.0, 3, 2)
    assert partition(mesh, case_named("bar-own-weight")) == Partition(
        free=tuple(range(1, 7)), fixed=(0,)
    )
    assert partition(mesh, case_named("bar-fixed-fixed-ramp")) == Partition(
        free=tuple(range(1, 6)), fixed=(0, 6)
    )


def test_free_block_picks_the_free_rows_and_columns() -> None:
    # Property: K_ff[i, j] = K[free[i], free[j]] and f_f[i] = f[free[i]].
    k = np.arange(16.0).reshape(4, 4)
    f = np.arange(4.0)
    part = Partition(free=(1, 2), fixed=(0, 3))
    kf, ff = free_block(k, f, part)
    assert np.array_equal(kf, np.array([[5.0, 6.0], [9.0, 10.0]]))
    assert np.array_equal(ff, np.array([1.0, 2.0]))
