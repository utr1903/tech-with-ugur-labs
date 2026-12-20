"""Checks that the answer key copied from part 1 stands alone."""

from __future__ import annotations

import subprocess
import sys

BARS = (
    "bar_tip_force",
    "bar_own_weight",
    "bar_fixed_fixed_ramp",
    "bar_taper_tip_force",
)

# Blocks SymPy, then evaluates u and N of each bar at x = 0.5.
SCRIPT = """
import importlib
import sys

sys.modules["sympy"] = None
for name in {bars!r}:
    module = importlib.import_module("answer_key." + name)
    values = dict.fromkeys(module.PARAMETERS, 1.0)
    print(name, module.u(0.5, **values), module.N(0.5, **values))
"""


def test_the_four_bar_solutions_import_without_sympy() -> None:
    # Property: the four bar solutions import without SymPy
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT.format(bars=BARS)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert len(result.stdout.splitlines()) == len(BARS)
