from __future__ import annotations

import json
from collections.abc import Callable

import httpx
import pytest
from structlog.testing import capture_logs

from app.bedrock.converse import ConverseResult, converse
from app.errors import BedrockError
from app.logging_setup import configure_logging, get_logger

_KEY = "ABSKsecret-bedrock-key-value"

type Handler = Callable[[httpx.Request], httpx.Response]


def _call(handler: Handler, model_id: str = "zai.glm-4.7") -> ConverseResult:
    return converse(
        key=_KEY,
        region="us-east-1",
        model_id=model_id,
        prompt="Say hi",
        max_tokens=50,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        log=get_logger(),
    )


def _ok(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "output": {
                "message": {
                    "role": "assistant",
                    "content": [
                        {"reasoningContent": {"reasoningText": {"text": "hmm"}}},
                        {"text": "Hi there!"},
                    ],
                }
            },
            "stopReason": "end_turn",
            "usage": {"inputTokens": 7, "outputTokens": 11, "totalTokens": 18},
        },
    )


def test_converse_request_shape() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(request)

    result = _call(handler, model_id="us.vendor/model:1")

    assert result == ConverseResult(
        status=200,
        error_type=None,
        text="Hi there!",
        input_tokens=7,
        output_tokens=11,
        stop_reason="end_turn",
    )
    request = seen[0]
    assert str(request.url) == (
        "https://bedrock-runtime.us-east-1.amazonaws.com"
        "/model/us.vendor%2Fmodel%3A1/converse"
    )
    assert request.headers["authorization"] == f"Bearer {_KEY}"
    body = json.loads(request.read())
    assert body == {
        "messages": [{"role": "user", "content": [{"text": "Say hi"}]}],
        "inferenceConfig": {"maxTokens": 50},
    }


def test_converse_403_is_result_not_raise() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            headers={
                "x-amzn-errortype": "AccessDeniedException:http://internal.amazon.com/"
            },
            json={"Message": "User: arn:aws:iam::123:user/x is not authorized"},
        )

    result = _call(handler, model_id="deepseek.v3.2")

    assert result.status == 403
    assert result.error_type == "AccessDeniedException"
    assert "not authorized" in result.text
    assert result.output_tokens == 0


def test_converse_error_type_from_body() -> None:
    result = _call(
        lambda _r: httpx.Response(
            400, json={"__type": "ValidationException", "message": "bad model"}
        )
    )

    assert result == ConverseResult(
        status=400,
        error_type="ValidationException",
        text="bad model",
        input_tokens=0,
        output_tokens=0,
        stop_reason=None,
    )


def test_converse_5xx_raises() -> None:
    with pytest.raises(BedrockError):
        _call(lambda _r: httpx.Response(503, text="unavailable"))


def test_converse_transport_error_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("proxy refused", request=request)

    with pytest.raises(BedrockError):
        _call(handler)


def test_converse_never_logs_key() -> None:
    def denied(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"Message": "no"})

    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with capture_logs() as logs:
        _call(_ok)
        _call(denied)
        with pytest.raises(BedrockError):
            _call(broken)

    assert logs
    assert _KEY not in repr(logs)


def test_converse_malformed_usage_is_zero() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        body = {
            "output": {"message": {"content": [{"text": "hi"}]}},
            "usage": {"inputTokens": "many", "outputTokens": None},
        }
        return httpx.Response(200, json=body)

    result = _call(handler)

    assert (result.input_tokens, result.output_tokens) == (0, 0)
    assert result.stop_reason is None


def test_transport_error_rendered_logs_never_contain_key(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    log = configure_logging(app_name="test")
    with pytest.raises(BedrockError):
        converse(
            key=_KEY,
            region="us-east-1",
            model_id="zai.glm-4.7",
            prompt="Say hi",
            max_tokens=50,
            client=httpx.Client(transport=httpx.MockTransport(broken)),
            log=log,
        )

    out = capsys.readouterr().out
    assert "Calling Bedrock Converse failed." in out
    assert "ConnectError" in out
    assert _KEY not in out
