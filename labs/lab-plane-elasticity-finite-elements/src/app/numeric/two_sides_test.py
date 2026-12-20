"""Checks that the hand-written side uses NumPy for storage only.

The scan reads the syntax tree, so it sees names, attributes, `@` and
imports. It cannot see whole-array arithmetic such as `a * b` or `a + b`
on two arrays: the operator looks the same on numbers and on arrays, and
that arithmetic is kept out of the loops by review and by the tests, not
by this scan.
"""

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
    "linalg", "einsum", "outer", "trace", "matmul", "eye",
}  # fmt: skip
# tensors.py may use NumPy's tensor arithmetic; crosscheck.py may use linalg.
TENSOR_SIDE = {"tensors.py", "crosscheck.py"}
MODULES = sorted(
    path
    for path in NUMERIC.rglob("*.py")
    if not path.name.endswith("_test.py")
    and path.name != "conftest.py"
    and path.name not in TENSOR_SIDE
)


def _numpy_names(tree: ast.AST) -> set[str]:
    """Every name NumPy is imported under in `tree`, `numpy` itself included."""
    names = {"numpy"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "numpy":
                    names.add(alias.asname or "numpy")
    return names


def _attribute_refusal(
    node: ast.Attribute, *, linalg_only: bool, numpy_names: set[str]
) -> str | None:
    """Why an attribute access hands arithmetic to NumPy, or None."""
    if node.attr == "linalg":
        return "np.linalg"
    if linalg_only:
        return None
    if isinstance(node.value, ast.Name) and node.value.id in numpy_names:
        return None if node.attr in ALLOWED_NUMPY else f"np.{node.attr}"
    return f".{node.attr}" if node.attr in BANNED_ATTRIBUTES else None


def _other_refusals(node: ast.AST) -> list[str]:
    """Refused `@`, `from numpy import` and `import numpy.x`, as reasons."""
    if isinstance(node, (ast.BinOp, ast.AugAssign)) and isinstance(
        node.op, ast.MatMult
    ):
        return ["@"]
    if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("numpy"):
        return [f"from {node.module} import"]
    if isinstance(node, ast.Import):
        return [f"import {a.name}" for a in node.names if a.name.startswith("numpy.")]
    return []


def _refusals(tree: ast.AST, *, linalg_only: bool = False) -> list[str]:
    """Every use in `tree` that hands arithmetic to NumPy, as `line: why`.

    With `linalg_only`, only `numpy.linalg`, `@` and `from numpy import`.
    """
    found = []
    numpy_names = _numpy_names(tree)
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.Attribute):
            why = _attribute_refusal(
                node, linalg_only=linalg_only, numpy_names=numpy_names
            )
            if why:
                found.append(f"{line}: {why}")
        else:
            found.extend(f"{line}: {why}" for why in _other_refusals(node))
    return found


@pytest.mark.parametrize("path", MODULES, ids=lambda p: p.name)
def test_numeric_modules_use_numpy_for_storage_only(path: Path) -> None:
    # Property: outside tensors.py and crosscheck.py no module uses np attributes
    # beyond storage, `@`, array reductions, `from numpy import` or numpy.linalg.
    assert _refusals(ast.parse(path.read_text())) == []


def test_tensors_module_never_uses_linalg_or_matmul() -> None:
    # Property: tensors.py may use einsum, trace and eye but no linalg, `@` or
    # `from numpy import`.
    source = (NUMERIC / "tensors.py").read_text()
    assert _refusals(ast.parse(source), linalg_only=True) == []


def test_the_scan_sees_each_kind_of_refused_use() -> None:
    # Property: the scan flags dot, sum, einsum, outer, trace, matmul, eye, @,
    # .T, from numpy import and linalg.
    source = (
        "import numpy as np\nimport numpy.linalg\nfrom numpy import dot\n"
        "x = np.dot(a, b)\ny = a @ b\nz = a.sum()\nw = a.T\nv = np.linalg.inv(a)\n"
        "u = np.einsum('i', a)\nt = np.outer(a, b)\ns = np.trace(a)\n"
        "r = np.matmul(a, b)\nq = np.eye(2)\np = np.sum(a)\n"
    )
    found = " ".join(_refusals(ast.parse(source)))
    for expected in (
        "np.dot", "np.sum", "np.einsum", "np.outer", "np.trace", "np.matmul",
        "np.eye", "@", ".sum", ".T", "from numpy import", "np.linalg",
    ):  # fmt: skip
        assert expected in found
    assert "np.linalg" in " ".join(_refusals(ast.parse(source), linalg_only=True))


def test_the_scan_follows_every_name_numpy_is_imported_under() -> None:
    # Property: `import numpy as xp` and plain `import numpy` are both seen as NumPy.
    source = "import numpy as xp\nimport numpy\na = xp.dot(b, c)\nd = numpy.sum(e)\n"
    assert _refusals(ast.parse(source)) == ["3: np.dot", "4: np.sum"]


def test_the_module_list_reaches_subfolders_and_skips_tests() -> None:
    # Property: no scanned path is a test file or a conftest, and cholesky.py is.
    names = {path.name for path in MODULES}
    assert "cholesky.py" in names
    assert not any(n.endswith("_test.py") or n == "conftest.py" for n in names)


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
