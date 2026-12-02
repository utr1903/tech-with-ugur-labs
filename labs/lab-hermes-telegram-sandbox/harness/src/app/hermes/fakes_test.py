"""Test fakes (no tests here): canned Hermes API responses shaped like v0.23.6.

Named `*_test.py` so it stays out of deptry's production scan, like every
other test-only module.
"""

from __future__ import annotations

import json
from collections.abc import Callable

import httpx

from app.hermes.client import HermesClient
from app.logging_setup import get_logger

type Handler = Callable[[httpx.Request], httpx.Response]

RUN_ID = "run_abc"


def sse(*events: dict[str, object], closed: bool = True) -> httpx.Response:
    """An SSE body the way Hermes writes it: `id:` + `data:` lines, comments."""
    chunks = [": open\n\n"]
    for event in events:
        chunks.append(f"id: {event.get('seq', '')}\ndata: {json.dumps(event)}\n\n")
        chunks.append(": keepalive\n\n")
    if closed:
        chunks.append(": stream closed\n\n")
    return httpx.Response(
        200,
        headers={"content-type": "text/event-stream"},
        content="".join(chunks).encode(),
    )


def tool_started(seq: int, tool: str, preview: str, call_id: str) -> dict[str, object]:
    return {
        "event": "tool.started",
        "run_id": RUN_ID,
        "tool": tool,
        "preview": preview,
        "tool_call_id": call_id,
        "seq": seq,
    }


def tool_completed(
    seq: int, tool: str, call_id: str, *, error: bool = False
) -> dict[str, object]:
    return {
        "event": "tool.completed",
        "run_id": RUN_ID,
        "tool": tool,
        "duration": 0,
        "error": error,
        "tool_call_id": call_id,
        "preview": "",
        "seq": seq,
    }


def run_completed(seq: int, output: str) -> dict[str, object]:
    return {
        "event": "run.completed",
        "run_id": RUN_ID,
        "output": output,
        "usage": {"input_tokens": 100, "output_tokens": 7, "total_tokens": 107},
        "completed": True,
        "seq": seq,
    }


def hermes(handler: Handler) -> HermesClient:
    return HermesClient(
        "http://hermes:8642",
        "k" * 32,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        log=get_logger(),
        reconnect_delay_s=0,
    )
