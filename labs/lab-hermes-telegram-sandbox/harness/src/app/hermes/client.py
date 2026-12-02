"""Drive the Hermes API server: health, runs, run events, sessions."""

from __future__ import annotations

import time

import httpx

from app.errors import HermesError
from app.hermes.models import RunResult, ToolCall, ToolResult
from app.hermes.run_events import RunEvents
from app.hermes.sse import parse_events
from app.logging_setup import Logger

__all__ = ["HermesClient", "RunResult", "ToolCall", "ToolResult"]

_SESSION_PAGE = 100


class _NotAcceptingRunsError(HermesError):
    """Hermes answered 503: it reports healthy a few seconds before it takes runs."""


class HermesClient:
    """A thin client for the endpoints the harness uses."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        *,
        client: httpx.Client,
        log: Logger,
        reconnect_delay_s: float = 1.0,
        ready_timeout_s: float = 60.0,
        ready_delay_s: float = 2.0,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._client = client
        self._log = log
        self._reconnect_delay_s = reconnect_delay_s
        self._ready_timeout_s = ready_timeout_s
        self._ready_delay_s = ready_delay_s

    def _json(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, object] | None = None,
        params: dict[str, int] | None = None,
        unavailable_is_retryable: bool = False,
    ) -> dict[str, object]:
        """One request; any transport error, HTTP error or non-object body raises.

        With `unavailable_is_retryable`, a 503 raises `_NotAcceptingRunsError`
        without an error log, so the caller can wait and try again.
        """
        try:
            self._log.info("Calling Hermes...", method=method, path=path)
            response = self._client.request(
                method,
                f"{self._base}{path}",
                headers=self._headers,
                json=body,
                params=params,
            )
            if unavailable_is_retryable and response.status_code == 503:
                raise _NotAcceptingRunsError(f"{method} {path} answered 503")
            response.raise_for_status()
            answer = response.json()
        except (httpx.HTTPError, ValueError) as err:
            self._log.exception("Calling Hermes failed.", method=method, path=path)
            raise HermesError(f"{method} {path} failed: {err}") from err
        else:
            self._log.info("Calling Hermes succeeded.", path=path)
        if not isinstance(answer, dict):
            raise HermesError(f"{method} {path} returned {type(answer).__name__}")
        return answer

    def health(self) -> dict[str, object]:
        """The /health document: status, platform and version."""
        return self._json("GET", "/health")

    def start_run(self, prompt: str) -> str:
        """Starts an agent run and returns its id (also its session id).

        Right after start-up Hermes passes /health but answers runs with 503
        for a few seconds, so a 503 is retried until `ready_timeout_s`.
        """
        deadline = time.monotonic() + self._ready_timeout_s
        while True:
            try:
                answer = self._json(
                    "POST",
                    "/v1/runs",
                    body={"input": prompt},
                    unavailable_is_retryable=True,
                )
            except _NotAcceptingRunsError as err:
                if time.monotonic() >= deadline:
                    waited = f"{self._ready_timeout_s:g} s"
                    raise HermesError(
                        f"Hermes is not accepting runs after {waited}"
                    ) from err
                self._log.warning(
                    "Hermes is not accepting runs yet; retrying...",
                    delay_s=self._ready_delay_s,
                )
                time.sleep(self._ready_delay_s)
            else:
                break
        run_id = answer.get("run_id")
        if not isinstance(run_id, str):
            raise HermesError("POST /v1/runs returned no run_id")
        return run_id

    def wait_run(self, run_id: str, *, timeout_s: float = 600) -> RunResult:
        """Follows the run's event stream until it completes, reconnecting as needed.

        A dropped stream is resumed with `last_seq`, so every event is
        applied once even if the server replays some of them. The deadline
        is checked on every line read, because keepalive comments would
        otherwise keep a stuck stream open forever.
        """
        deadline = time.monotonic() + timeout_s
        events = RunEvents(run_id=run_id, log=self._log)
        try:
            self._log.info("Waiting for run...", run_id=run_id, timeout_s=timeout_s)
            result = self._wait(events, deadline, timeout_s)
        except HermesError:
            self._log.exception("Waiting for run failed.", run_id=run_id)
            raise
        else:
            self._log.info(
                "Waiting for run succeeded.",
                run_id=run_id,
                tool_calls=len(result.tool_calls),
                output_tokens=result.output_tokens,
            )
            return result

    def _wait(self, events: RunEvents, deadline: float, timeout_s: float) -> RunResult:
        while events.result is None:
            _check_deadline(events.run_id, deadline, timeout_s)
            self._follow(events, deadline, timeout_s)
            if events.result is None:
                time.sleep(self._reconnect_delay_s)
        return events.result

    def _follow(self, events: RunEvents, deadline: float, timeout_s: float) -> None:
        """Reads one connection's worth of events; a dropped stream just returns."""
        params = {} if events.last_seq is None else {"last_seq": events.last_seq}
        url = f"{self._base}/v1/runs/{events.run_id}/events"
        try:
            with self._client.stream(
                "GET", url, params=params, headers=self._headers
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    _check_deadline(events.run_id, deadline, timeout_s)
                    for event in parse_events((line,)):
                        events.add(event)
                    if events.result is not None:
                        return
        except httpx.TransportError:
            self._log.warning(
                "Run event stream dropped.",
                run_id=events.run_id,
                last_seq=events.last_seq,
            )
        except httpx.HTTPStatusError as err:
            raise HermesError(f"run events for {events.run_id}: {err}") from err

    def session_model(self, run_id: str) -> str:
        """The model the run's session actually used, from /api/sessions."""
        rows = self._json("GET", "/api/sessions", params={"limit": _SESSION_PAGE})
        for row in _rows(rows):
            if row.get("id") == run_id and isinstance(row.get("model"), str):
                return str(row["model"])
        raise HermesError(f"no session with a model for {run_id}")

    def tool_results(self, run_id: str) -> tuple[ToolResult, ...]:
        """Every tool result the agent received in the run, in order."""
        rows = self._json("GET", f"/api/sessions/{run_id}/messages")
        return tuple(
            ToolResult(
                name=str(row.get("tool_name") or ""), content=str(row["content"])
            )
            for row in _rows(rows)
            if row.get("role") == "tool" and isinstance(row.get("content"), str)
        )


def _check_deadline(run_id: str, deadline: float, timeout_s: float) -> None:
    if time.monotonic() >= deadline:
        raise HermesError(f"run {run_id} timed out after {timeout_s}s")


def _rows(body: dict[str, object]) -> list[dict[str, object]]:
    data = body.get("data")
    if not isinstance(data, list):
        raise HermesError("response has no data list")
    return [row for row in data if isinstance(row, dict)]
