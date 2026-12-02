"""Read the JSON payload out of a tool result as Hermes stores it.

Hermes keeps each tool result as text. An MCP result is stored as
`{"result": "<the tool's JSON, as a string>"}`, and when it is longer than a
few characters that is wrapped in an `<untrusted_tool_result>` block with a
short preamble. Terminal results are a JSON envelope with the command's
output.
"""

from __future__ import annotations

import json


def _object(text: str) -> dict[str, object] | None:
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _outer(content: str) -> dict[str, object] | None:
    direct = _object(content)
    if direct is not None:
        return direct
    start, end = content.find("{"), content.rfind("}")
    if start == -1 or end <= start:
        return None
    return _object(content[start : end + 1])


def tool_json(content: str) -> dict[str, object] | None:
    """The tool's own JSON object, or None if the result holds no whole object."""
    outer = _outer(content)
    if outer is None:
        return None
    inner = outer.get("result")
    if len(outer) == 1 and isinstance(inner, str):
        return _object(inner) or outer
    return outer


def tool_text(content: str) -> str:
    """A terminal result's command output, or the raw content if it has none."""
    envelope = tool_json(content)
    output = envelope.get("output") if envelope else None
    return output if isinstance(output, str) else content
