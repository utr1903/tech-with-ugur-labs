"""Tests that the committed answer key is current and correct."""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

import pytest

import answer_key
from app.cases.model import Case
from app.key.source import (
    module_name,
    module_source,
    parameters_of,
    registry_source,
)
from app.reference.section import numbers
from app.solve.model import Solution
from app.symbols import KEY_NAMES, L, X

KEY_DIRECTORY = Path(answer_key.__file__).parent
Solved = tuple[tuple[Case, Solution], ...]


def test_there_is_one_entry_per_solution(solved: Solved) -> None:
    # Property: 16 solutions, each with the fields of its theory.
    assert len(solved) == 16
    assert len(answer_key.SOLUTIONS) == 16
    for (case, theory), solution in answer_key.SOLUTIONS.items():
        assert (solution.case, solution.theory) == (case, theory)
        assert set(solution.fields) == (
            {"u", "N"} if theory == "bar" else {"w", "phi", "M", "V"}
        )


def test_the_committed_files_are_what_the_generator_writes(solved: Solved) -> None:
    # Property: a stale key fails here, not only in the end-to-end run.
    expected = {"__init__.py": registry_source(solved)}
    for case, solution in solved:
        expected[f"{module_name(case.name, solution.theory)}.py"] = module_source(
            case, solution
        )
    on_disk = {p.name for p in KEY_DIRECTORY.glob("*.py")}
    assert on_disk == set(expected)
    for name, text in expected.items():
        assert (KEY_DIRECTORY / name).read_text(encoding="utf-8") == text, name


def test_the_key_equals_the_symbolic_solution(solved: Solved) -> None:
    # Property: at five points every field matches its SymPy expression.
    for case, solution in solved:
        values = numbers(case)
        entry = answer_key.SOLUTIONS[(case.name, solution.theory)]
        parameters = {
            KEY_NAMES[s]: v
            for s, v in values.items()
            if KEY_NAMES[s] in entry.parameters
        }
        assert set(parameters) == set(entry.parameters)
        for field, expr in solution.fields.items():
            points = [values[L] * f for f in (0.0, 0.25, 0.5, 0.75, 1.0)]
            exact = [float(expr.subs({**values, X: x})) for x in points]
            # Zero is only as exact as the field is large over the member;
            # the 1e-6 keeps a field that is zero everywhere from demanding more.
            floor = 1e-12 * max([abs(e) for e in exact] + [1e-6])
            for x, want in zip(points, exact, strict=True):
                got = entry.fields[field](x, **parameters)
                assert got == pytest.approx(want, rel=1e-12, abs=floor), (
                    case.name,
                    solution.theory,
                    field,
                    x,
                )


def test_the_key_runs_without_sympy_or_numpy() -> None:
    # Property: the package imports and evaluates with sympy blocked.
    code = (
        "import sys\n"
        "sys.modules['sympy'] = None\n"
        "import answer_key\n"
        "for solution in answer_key.SOLUTIONS.values():\n"
        "    arguments = {name: 2.0 for name in solution.parameters}\n"
        "    field = next(iter(solution.fields.values()))\n"
        "    field(0.5, **arguments)\n"
        "assert 'numpy' not in sys.modules\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


def test_every_docstring_names_only_the_loads_its_case_has(solved: Solved) -> None:
    # Property: a module mentions q only when it has a distributed load.
    for case, solution in solved:
        docstring = ast.get_docstring(ast.parse(module_source(case, solution))) or ""
        has_load = any(n in parameters_of(solution) for n in ("q", "q0"))
        assert bool(re.search(r"\bq\b", docstring)) == has_load, case.name
        assert ("jumps" in docstring) == (case.name == "beam-simple-midspan-force")
        assert ("EA(x)" in docstring) == (case.name == "bar-taper-tip-force")
