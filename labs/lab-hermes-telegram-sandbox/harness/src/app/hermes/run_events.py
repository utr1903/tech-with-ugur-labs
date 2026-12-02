"""Fold the events of one run into a RunResult, ignoring replays."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.errors import HermesError
from app.hermes.models import RunResult, ToolCall
from app.logging_setup import Logger


def _str(event: dict[str, object], key: str) -> str:
    value = event.get(key)
    return value if isinstance(value, str) else ""


def _int(mapping: object, key: str) -> int:
    value = mapping.get(key) if isinstance(mapping, dict) else None
    return value if isinstance(value, int) else 0


@dataclass
class RunEvents:
    """Accumulates the events of one run, across reconnects."""

    run_id: str
    log: Logger
    last_seq: int | None = None
    result: RunResult | None = None
    _started: dict[str, ToolCall] = field(default_factory=dict)
    _completed: dict[str, ToolCall] = field(default_factory=dict)

    def add(self, event: dict[str, object]) -> None:
        """Applies one event; events at or before `last_seq` were seen already."""
        seq = event.get("seq")
        if isinstance(seq, int):
            if self.last_seq is not None and seq <= self.last_seq:
                return
            self.last_seq = seq
        match event.get("event"):
            case "tool.started":
                self._tool_started(event)
            case "tool.completed":
                self._tool_completed(event)
            case "run.completed":
                self.result = self._finish(event)
            case "run.failed":
                raise HermesError(
                    f"run {self.run_id} failed: {event.get('error') or event}"
                )
            case _:
                pass

    def _tool_started(self, event: dict[str, object]) -> None:
        call = ToolCall(
            name=_str(event, "tool"), preview=_str(event, "preview"), error=False
        )
        self._started[_str(event, "tool_call_id")] = call
        self.log.info("Agent tool call started.", tool=call.name, preview=call.preview)

    def _tool_completed(self, event: dict[str, object]) -> None:
        call_id = _str(event, "tool_call_id")
        started = self._started.get(call_id)
        error = event.get("error") is True
        name = _str(event, "tool")
        preview = started.preview if started else ""
        self._completed[call_id] = ToolCall(name=name, preview=preview, error=error)
        self.log.info("Agent tool call completed.", tool=name, error=error)

    def _finish(self, event: dict[str, object]) -> RunResult:
        # Started calls in start order, then any whose start was never seen
        # (for example, emitted before a resumed stream's last_seq).
        calls = tuple(
            self._completed.get(call_id, started)
            for call_id, started in self._started.items()
        ) + tuple(
            call
            for call_id, call in self._completed.items()
            if call_id not in self._started
        )
        usage = event.get("usage")
        return RunResult(
            run_id=self.run_id,
            status="completed",
            output=_str(event, "output"),
            tool_calls=calls,
            input_tokens=_int(usage, "input_tokens"),
            output_tokens=_int(usage, "output_tokens"),
        )
