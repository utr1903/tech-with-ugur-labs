"""Checks the exact solutions of the three plane problems."""

from __future__ import annotations

import subprocess
import sys

from plane_key import SOLUTIONS, cantilever_end_shear

STEEL = {"E": 210e9, "nu": 0.3}
L, H, B = 1.0, 0.1, 0.05
SECOND_MOMENT = B * H**3 / 12

# Blocks SymPy, then evaluates every function of every module at (0.05, 0.01).
SCRIPT = """
import sys

sys.modules["sympy"] = None
import plane_key

count = 0
for module in plane_key.SOLUTIONS.values():
    values = dict.fromkeys(module.PARAMETERS, 1.0)
    values["nu"] = 0.3
    for name in ("u", "w", "sigma_xx", "sigma_zz", "sigma_xz"):
        getattr(module, name)(0.05, 0.01, **values)
        count += 1
print(count)
"""


def shear(root: float = 0.0) -> dict[str, float]:
    """The end shear parameters of the lab's beam, tip load 10 kN."""
    return {**STEEL, "I": SECOND_MOMENT, "P": 1e4, "L": L, "h": H, "root": root}


def test_plane_key_imports_without_sympy() -> None:
    # Property: every module imports with SymPy blocked and all 15 functions evaluate.
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "15"
    assert set(SOLUTIONS) == {
        "patch",
        "cantilever-end-moment",
        "cantilever-end-shear",
    }


def test_end_shear_tip_is_bending_term() -> None:
    # Property: w(L, 0) with root=0 equals P L^3 / (3 E I) to 1e-14 relative.
    p = shear()
    tip = cantilever_end_shear.w(L, 0.0, **p)
    expected = p["P"] * L**3 / (3 * p["E"] * SECOND_MOMENT)
    assert abs(tip - expected) <= 1e-14 * abs(expected)


def test_end_shear_tractions() -> None:
    # Property: faces z = +-h/2 are traction free and the tip shear carries P to 1e-10.
    p = shear()
    for x in (0.0, 0.3, L):
        for z in (-H / 2, H / 2):
            assert abs(cantilever_end_shear.sigma_xz(x, z, **p)) <= 1e-9
            assert cantilever_end_shear.sigma_zz(x, z, **p) == 0.0
    n = 101
    step = H / (n - 1)
    total = 0.0
    for i in range(n):
        weight = 1 if i in (0, n - 1) else (4 if i % 2 else 2)
        z = -H / 2 + i * step
        total += weight * cantilever_end_shear.sigma_xz(L, z, **p)
    total *= step / 3 * B
    assert abs(total - p["P"]) <= 1e-10 * p["P"]
