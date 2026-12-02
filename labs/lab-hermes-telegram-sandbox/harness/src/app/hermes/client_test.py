from __future__ import annotations

import httpx
import pytest
from structlog.testing import capture_logs

from app.errors import HermesError
from app.hermes.client import RunResult, ToolCall, ToolResult
from app.hermes.fixtures import (
    RUN_ID,
    hermes,
    run_completed,
    sse,
    tool_completed,
    tool_started,
)

_SEARCH = "mcp__websearch__search"
_READ = "mcp__websearch__read_url"


def test_health_and_start_run_send_bearer_key() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "ok", "version": "0.23.6"})
        return httpx.Response(200, json={"run_id": RUN_ID, "status": "started"})

    client = hermes(handler)

    assert client.health() == {"status": "ok", "version": "0.23.6"}
    assert client.start_run("hi") == RUN_ID
    assert all(r.headers["authorization"] == "Bearer " + "k" * 32 for r in seen)
    assert seen[1].method == "POST"
    assert seen[1].url.path == "/v1/runs"
    assert seen[1].read() == b'{"input":"hi"}'


def test_start_run_http_error_raises() -> None:
    client = hermes(lambda _r: httpx.Response(401, json={"error": "bad key"}))

    with pytest.raises(HermesError):
        client.start_run("hi")


def test_wait_run_collects_tools_and_usage() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == f"/v1/runs/{RUN_ID}/events"
        return sse(
            tool_started(0, _SEARCH, "python release", "c1"),
            tool_completed(1, _SEARCH, "c1"),
            {"event": "message.delta", "delta": "Py", "seq": 2},
            tool_started(3, _READ, "https://example.com", "c2"),
            tool_completed(4, _READ, "c2", error=True),
            run_completed(5, "Python 3.12"),
        )

    with capture_logs() as logs:
        result = hermes(handler).wait_run(RUN_ID)

    assert result == RunResult(
        run_id=RUN_ID,
        status="completed",
        output="Python 3.12",
        tool_calls=(
            ToolCall(name=_SEARCH, preview="python release", error=False),
            ToolCall(name=_READ, preview="https://example.com", error=True),
        ),
        input_tokens=100,
        output_tokens=7,
    )
    events = [entry["event"] for entry in logs]
    assert events.count("Agent tool call started.") == 2
    assert events.count("Agent tool call completed.") == 2


def test_wait_run_resumes_without_duplicates() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            # The stream drops after two events, before the run finishes.
            return sse(
                tool_started(0, _SEARCH, "q", "c1"),
                tool_completed(1, _SEARCH, "c1"),
                closed=False,
            )
        # A server that replays an already-seen event must not double it.
        return sse(tool_completed(1, _SEARCH, "c1"), run_completed(2, "done"))

    with capture_logs() as logs:
        result = hermes(handler).wait_run(RUN_ID)

    assert "last_seq" not in requests[0].url.params
    assert requests[1].url.params["last_seq"] == "1"
    assert result.tool_calls == (ToolCall(name=_SEARCH, preview="q", error=False),)
    assert result.output == "done"
    assert [e["event"] for e in logs].count("Agent tool call completed.") == 1


def test_wait_run_resumes_after_transport_error() -> None:
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ReadError("connection reset")
        return sse(run_completed(0, "ok"))

    assert hermes(handler).wait_run(RUN_ID).output == "ok"


def test_wait_run_failed_run_raises() -> None:
    client = hermes(
        lambda _r: sse({"event": "run.failed", "error": "model said no", "seq": 0})
    )

    with pytest.raises(HermesError, match="model said no"):
        client.wait_run(RUN_ID)


def test_wait_run_times_out() -> None:
    client = hermes(lambda _r: sse(closed=False))

    with pytest.raises(HermesError, match="timed out"):
        client.wait_run(RUN_ID, timeout_s=0)


def test_session_model_from_sessions() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/sessions"
        rows = [
            {"id": "run_other", "model": "x"},
            {"id": RUN_ID, "model": "zai.glm-4.7"},
        ]
        return httpx.Response(200, json={"object": "list", "data": rows})

    assert hermes(handler).session_model(RUN_ID) == "zai.glm-4.7"


def test_session_model_missing_raises() -> None:
    client = hermes(lambda _r: httpx.Response(200, json={"data": []}))

    with pytest.raises(HermesError, match=RUN_ID):
        client.session_model(RUN_ID)


def test_tool_results_from_messages() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == f"/api/sessions/{RUN_ID}/messages"
        rows = [
            {"role": "user", "content": "search it", "tool_name": None},
            {"role": "assistant", "content": "", "tool_calls": [{"id": "c1"}]},
            {
                "role": "tool",
                "content": '<untrusted_tool_result>{"ok": true}',
                "tool_call_id": "c1",
                "tool_name": _SEARCH,
            },
            {"role": "assistant", "content": "Done."},
            {"role": "session_meta", "content": None},
        ]
        return httpx.Response(200, json={"object": "list", "data": rows})

    assert hermes(handler).tool_results(RUN_ID) == (
        ToolResult(name=_SEARCH, content='<untrusted_tool_result>{"ok": true}'),
    )
