from __future__ import annotations

import httpx
import pytest

from app.commands import check
from app.errors import CheckFailedError
from app.hermes.fakes_test import RUN_ID, Handler, hermes, run_completed, sse
from app.logging_setup import get_logger
from app.settings import load_settings

_SETTINGS = load_settings({"API_SERVER_KEY": "k" * 32})


def _stack(
    *,
    version: str = "0.23.6",
    model: str = "zai.glm-4.7",
    completed: dict[str, object] | None = None,
) -> Handler:
    """A fake Hermes answering the four calls `check` makes."""

    def handler(request: httpx.Request) -> httpx.Response:
        match request.url.path:
            case "/health":
                body = {"status": "ok", "platform": "hermes-agent", "version": version}
                return httpx.Response(200, json=body)
            case "/v1/runs":
                return httpx.Response(200, json={"run_id": RUN_ID})
            case "/api/sessions":
                return httpx.Response(
                    200, json={"data": [{"id": RUN_ID, "model": model}]}
                )
            case _:
                return sse(completed or run_completed(0, "ready"))

    return handler


def _verdicts(out: str) -> list[str]:
    """Reader lines only; unconfigured structlog also prints to stdout in tests."""
    return [line for line in out.splitlines() if line.startswith(("PASS", "FAIL"))]


def _tools(names: tuple[str, ...]) -> check.ToolLister:
    return lambda _url: names


def test_check_passes(capsys: pytest.CaptureFixture[str]) -> None:
    check.run(
        _SETTINGS,
        hermes=hermes(_stack()),
        list_tools=_tools(("search", "read_url")),
        log=get_logger(),
    )

    lines = _verdicts(capsys.readouterr().out)
    assert len(lines) == 4
    assert all(line.startswith("PASS") for line in lines)


def test_check_fails_on_version_mismatch(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(CheckFailedError, match="version"):
        check.run(
            _SETTINGS,
            hermes=hermes(_stack(version="0.22.0")),
            list_tools=_tools(("search", "read_url")),
            log=get_logger(),
        )

    assert _verdicts(capsys.readouterr().out) == [
        "FAIL  Hermes is healthy and on the pinned version "
        "(status ok, version 0.22.0, expected 0.23.6)"
    ]


def test_check_fails_on_wrong_model() -> None:
    with pytest.raises(CheckFailedError, match="model"):
        check.run(
            _SETTINGS,
            hermes=hermes(_stack(model="deepseek.v3.2")),
            list_tools=_tools(("search", "read_url")),
            log=get_logger(),
        )


def test_check_fails_on_missing_tool() -> None:
    with pytest.raises(CheckFailedError, match="tools"):
        check.run(
            _SETTINGS,
            hermes=hermes(_stack()),
            list_tools=_tools(("search",)),
            log=get_logger(),
        )


def test_check_fails_when_model_call_failed() -> None:
    # Hermes still emits run.completed when the model call errors: the
    # error text becomes the output and no tokens are counted.
    failed = run_completed(0, "Error: Bedrock returned AccessDeniedException")
    failed["usage"] = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}

    with pytest.raises(CheckFailedError, match="tiny agent run"):
        check.run(
            _SETTINGS,
            hermes=hermes(_stack(completed=failed)),
            list_tools=_tools(("search", "read_url")),
            log=get_logger(),
        )
