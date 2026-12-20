"""Checks that the hand-written side uses NumPy for storage only."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

import pytest

NUMERIC = Path(__file__).parent
SRC = NUMERIC.parents[1]
# The only NumPy names the loops may use: storage and type annotations.
ALLOWED_NUMPY = {"zeros", "array", "ndarray", "float64"}
# Array methods and attributes that do the arithmetic the loops must show.
BANNED_ATTRIBUTES = {
    "sum", "dot", "max", "min", "prod", "cumsum", "mean", "T",
    "linalg", "einsum", "outer", "trace",
}  # fmt: skip
MODULES = sorted(
    path
    for path in NUMERIC.glob("*.py")
    if not path.name.endswith("_test.py") and path.name != "crosscheck.py"
)


def _refusals(tree: ast.AST) -> list[str]:
    """Every use in `tree` that hands arithmetic to NumPy, as `line: why`."""
    found = []
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id in ("np", "numpy"):
                if node.attr not in ALLOWED_NUMPY:
                    found.append(f"{line}: np.{node.attr}")
            elif node.attr in BANNED_ATTRIBUTES:
                found.append(f"{line}: .{node.attr}")
        elif isinstance(node, (ast.BinOp, ast.AugAssign)) and isinstance(
            node.op, ast.MatMult
        ):
            found.append(f"{line}: @")
        elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith(
            "numpy"
        ):
            found.append(f"{line}: from {node.module} import")
        elif isinstance(node, ast.Import):
            found.extend(
                f"{line}: import {alias.name}"
                for alias in node.names
                if alias.name.startswith("numpy.")
            )
    return found


@pytest.mark.parametrize("path", MODULES, ids=lambda p: p.name)
def test_numeric_modules_use_numpy_for_storage_only(path: Path) -> None:
    # Property: outside crosscheck.py no module uses np attributes beyond storage,
    # `@`, array reductions, `from numpy import` or numpy.linalg.
    assert _refusals(ast.parse(path.read_text())) == []


def test_the_scan_sees_each_kind_of_refused_use() -> None:
    # Property: the scan flags np.dot, @, .sum(), .T, from numpy import and linalg.
    source = (
        "import numpy as np\nimport numpy.linalg\nfrom numpy import dot\n"
        "x = np.dot(a, b)\ny = a @ b\nz = a.sum()\nw = a.T\nv = np.linalg.inv(a)\n"
    )
    found = " ".join(_refusals(ast.parse(source)))
    for expected in ("np.dot", "@", ".sum", ".T", "from numpy import", "np.linalg"):
        assert expected in found


def test_numeric_modules_import_without_sympy() -> None:
    # Property: every app.numeric module imports with SymPy made unimportable.
    names = [path.stem for path in sorted(NUMERIC.glob("*.py")) if path.stem[0] != "_"]
    names = [n for n in names if not n.endswith("_test")]
    code = (
        "import importlib, sys\n"
        f"sys.path.insert(0, {str(SRC)!r})\n"
        "sys.modules['sympy'] = None\n"
        f"for name in {names!r}:\n"
        "    importlib.import_module(f'app.numeric.{name}')\n"
    )
    done = subprocess.run(
        [sys.executable, "-I", "-c", code], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
