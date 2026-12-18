"""Lecture step 7: the text of the answer key's files.

One module per solution (a plain function for each field) and a registry
that lists them all. Everything here is a pure function of the solutions,
so the same solutions always give the same bytes.
"""

from __future__ import annotations

from collections.abc import Sequence

import sympy as sp

from app.cases.model import Case
from app.key.printer import expression_source, ordered, parameter_names
from app.key.signs import GENERATED_MARK, PACKAGE_SIGNS, module_signs
from app.solve.model import Solution

# How each field is described in its function's docstring.
FIELD_NAMES = {
    "u": "Axial displacement u",
    "N": "Normal force N",
    "w": "Deflection w",
    "phi": "Rotation phi",
    "M": "Bending moment M",
    "V": "Shear force V",
}
# Terms that make a field switch on at a point load.
JUMPING = (sp.SingularityFunction, sp.Heaviside, sp.Piecewise)
THEORY_NAMES = {"euler-bernoulli": "Euler-Bernoulli", "timoshenko": "Timoshenko"}

INTRO = """\
Exact solution of one of the lab's load cases, for checking numerical methods.
Needs only the standard library."""

JUMP_NOTE = """\
V jumps at the point load and the function returns the right-hand value for
x at or beyond it, so a caller whose coordinate differs from the load point
by rounding gets the other branch: evaluate V away from the load point."""

# What a parameter may be, for the parameters that are not simply positive.
RANGE_NOTES = {
    "alpha": """\
alpha is the taper, EA(x) = EA0 (1 - alpha x / L), valid for 0 < alpha < 1:
alpha = 0 (no taper) divides by zero in u, whose limit there is the uniform
bar's P x / EA0, and alpha = 1 leaves no area at x = L.""",
}

REGISTRY_HEADER = '''\
"""Exact solutions of the lab's {count} load cases. {mark}

For checking numerical methods. Each module holds one solution as plain
functions of x; every function takes all the module's parameters as
keyword-only floats, so one dict serves every field. Needs only the standard
library.

{signs}
"""
'''

REGISTRY_BODY = '''
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from answer_key import (
{imports})


@dataclass(frozen=True)
class Solution:
    """One exact solution: case, theory, parameters and field functions."""

    case: str
    theory: str  # "bar" | "euler-bernoulli" | "timoshenko"
    parameters: tuple[str, ...]
    fields: Mapping[str, Callable[..., float]]


SOLUTIONS: Mapping[tuple[str, str], Solution] = {{
{entries}}}
'''


def module_name(case: str, theory: str) -> str:
    """The module of a solution: bar_tip_force, beam_simple_uniform_timoshenko."""
    base = case.replace("-", "_")
    return base if theory == "bar" else f"{base}_{theory.replace('-', '_')}"


def parameters_of(solution: Solution) -> tuple[str, ...]:
    """The sorted union of the parameters of every field of `solution`."""
    return ordered(n for e in solution.fields.values() for n in parameter_names(e))


def _tuple_of(names: tuple[str, ...]) -> str:
    """A tuple of strings in double quotes, e.g. ("EI", "L")."""
    inner = ", ".join(f'"{name}"' for name in names)
    return f"({inner},)" if len(names) == 1 else f"({inner})"


def _function(field: str, source: str, parameters: tuple[str, ...]) -> str:
    """One field as a function of x with the module's keyword-only parameters."""
    signature = ", ".join(f"{name}: float" for name in parameters)
    return (
        f"def {field}(x: float, *, {signature}) -> float:\n"
        f'    """{FIELD_NAMES[field]} at 0 <= x <= L."""\n'
        f"    return {source}\n"
    )


def module_source(case: Case, solution: Solution) -> str:
    """The text of one solution's module."""
    sources = {f: expression_source(e) for f, e in solution.fields.items()}
    parameters = parameters_of(solution)
    theory = THEORY_NAMES.get(solution.theory)
    label = f"{case.title} ({theory})" if theory else case.title
    docstring = [
        f"{label}: exact solution. {GENERATED_MARK}",
        "",
        INTRO,
        "",
        module_signs(solution, parameters),
    ]
    if "V" in sources and solution.fields["V"].has(*JUMPING):
        docstring += ["", JUMP_NOTE]
    for name in parameters:
        if name in RANGE_NOTES:
            docstring += ["", RANGE_NOTES[name]]
    lines = [
        '"""' + "\n".join(docstring) + '\n"""',
        "",
        "from __future__ import annotations",
        "",
    ]
    if any("math." in source for source in sources.values()):
        lines += ["import math", ""]
    lines += [f"PARAMETERS = {_tuple_of(parameters)}", ""]
    functions = [_function(f, s, parameters) for f, s in sources.items()]
    return "\n".join(lines) + "\n\n" + "\n\n".join(functions)


def registry_source(pairs: Sequence[tuple[Case, Solution]]) -> str:
    """The text of the package's `__init__`: `Solution` and `SOLUTIONS`."""
    named = [(c.name, s, module_name(c.name, s.theory)) for c, s in pairs]
    imports = "".join(f"    {m},\n" for m in sorted(m for _, _, m in named))
    entries = []
    for case, solution, module in named:
        fields = "".join(f'            "{f}": {module}.{f},\n' for f in solution.fields)
        entries.append(
            f'    ("{case}", "{solution.theory}"): Solution(\n'
            f'        case="{case}",\n'
            f'        theory="{solution.theory}",\n'
            f"        parameters={module}.PARAMETERS,\n"
            f"        fields={{\n{fields}        }},\n"
            "    ),\n"
        )
    count = len({case.name for case, _ in pairs})
    header = REGISTRY_HEADER.format(
        count=count, mark=GENERATED_MARK, signs=PACKAGE_SIGNS
    )
    return header + REGISTRY_BODY.format(imports=imports, entries="".join(entries))
