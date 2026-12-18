"""Tests that the committed answer key is current and correct."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

import answer_key
from app.cases.model import Case
from app.key.source import module_name, module_source, registry_source
from app.reference.section import numbers
from app.solve.model import Solution
from app.symbols import KEY_NAMES, L, X

KEY_DIRECTORY = Path(answer_key.__file__).parent
Solved = tuple[tuple[Case, Solution], ...]


def test_there_is_one_entry_per_solution() -> None:
    # Property: 16 solutions, each with the fields of its theory.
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
            for fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
                x = values[L] * fraction
                exact = float(expr.subs({**values, X: x}))
                got = entry.fields[field](x, **parameters)
                assert got == pytest.approx(exact, rel=1e-12, abs=1e-18), (
                    case.name,
                    solution.theory,
                    field,
                    fraction,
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
