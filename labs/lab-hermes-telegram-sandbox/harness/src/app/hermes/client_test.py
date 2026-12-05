from __future__ import annotations

import time
from collections.abc import Iterator

import httpx
import pytest
from structlog.testing import capture_logs

from app.errors import HermesError
from app.hermes.client import HermesClient, RunResult, ToolCall, ToolResult
from app.hermes.fakes_test import (
    RUN_ID,
    hermes,
    run_completed,
    sse,
    tool_completed,
    tool_started,
)
from app.logging_setup import configure_logging, get_logger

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
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(401, json={"error": "bad key"})

    client = hermes(handler)

    with pytest.raises(HermesError):
        client.start_run("hi")
    assert len(calls) == 1  # only "not ready yet" (503) is retried


def test_start_run_retries_while_hermes_warms_up() -> None:
    answers = iter([503, 503, 200])
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        status = next(answers)
        if status == 503:
            return httpx.Response(503, text="Service Unavailable")
        return httpx.Response(200, json={"run_id": RUN_ID})

    client = hermes(handler)

    with capture_logs() as logs:
        assert client.start_run("hi") == RUN_ID
    assert len(calls) == 3
    waits = [e for e in logs if e["log_level"] == "warning"]
    assert len(waits) == 2
    assert not [e for e in logs if e["log_level"] == "error"]


def test_start_run_gives_up_when_hermes_never_accepts_runs() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(503, text="Service Unavailable")

    client = HermesClient(
        "http://hermes:8642",
        "k" * 32,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        log=get_logger(),
        ready_timeout_s=0,
        ready_delay_s=0,
    )

    with pytest.raises(HermesError, match="not accepting runs"):
        client.start_run("hi")
    assert len(calls) == 1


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


def test_wait_run_times_out_inside_a_keepalive_stream() -> None:
    def keepalives() -> Iterator[bytes]:
        while True:
            time.sleep(0.01)
            yield b": keepalive\n\n"

    client = hermes(lambda _r: httpx.Response(200, content=keepalives()))

    started = time.monotonic()
    with pytest.raises(HermesError, match="timed out"):
        client.wait_run(RUN_ID, timeout_s=0.1)
    assert time.monotonic() - started < 2


def test_wait_run_keeps_completed_only_tool_calls() -> None:
    # The stream resumed after tool.started was missed: only the completion is seen.
    client = hermes(
        lambda _r: sse(
            tool_completed(4, _READ, "c9", error=True), run_completed(5, "x")
        )
    )

    assert client.wait_run(RUN_ID).tool_calls == (
        ToolCall(name=_READ, preview="", error=True),
    )


def test_transport_error_logs_never_contain_api_key(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    log = configure_logging(app_name="test")
    client = HermesClient(
        "http://hermes:8642",
        "api-server-key-0123456789",
        client=httpx.Client(transport=httpx.MockTransport(broken)),
        log=log,
    )
    with pytest.raises(HermesError):
        client.start_run("hi")

    out = capsys.readouterr().out
    assert "Calling Hermes failed." in out
    assert "api-server-key-0123456789" not in out
