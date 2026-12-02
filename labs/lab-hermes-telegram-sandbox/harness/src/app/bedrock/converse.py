"""One Bedrock Converse call with the bearer API key, no AWS SDK."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

import httpx

from app.errors import BedrockError
from app.logging_setup import Logger

_CLIENT_ERRORS = range(400, 500)


@dataclass(frozen=True)
class ConverseResult:
    """A Converse answer, or the 4xx Bedrock gave instead."""

    status: int
    error_type: str | None
    text: str
    input_tokens: int
    output_tokens: int
    # Why the model stopped (`end_turn`, `max_tokens`, ...); None on a 4xx.
    stop_reason: str | None = None


def _endpoint(region: str, model_id: str) -> str:
    return (
        f"https://bedrock-runtime.{region}.amazonaws.com"
        f"/model/{quote(model_id, safe='')}/converse"
    )


def _body(response: httpx.Response) -> dict[str, object]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _count(usage: object, key: str) -> int:
    """A token count, or 0 when the usage block is missing or malformed."""
    value = usage.get(key) if isinstance(usage, dict) else None
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _error(response: httpx.Response) -> ConverseResult:
    """A 4xx: the error type comes from the body or the x-amzn-errortype header."""
    body = _body(response)
    header = response.headers.get("x-amzn-errortype", "")
    error_type = body.get("__type") or header.split(":", 1)[0] or None
    message = body.get("message") or body.get("Message") or response.text
    return ConverseResult(
        status=response.status_code,
        error_type=str(error_type).rsplit("#", 1)[-1] if error_type else None,
        text=str(message),
        input_tokens=0,
        output_tokens=0,
    )


def _answer(response: httpx.Response) -> ConverseResult:
    """A 200: concatenated text blocks (reasoning blocks are left out) and usage."""
    body = _body(response)
    output = body.get("output")
    message = output.get("message") if isinstance(output, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    blocks = content if isinstance(content, list) else []
    text = "".join(
        str(block["text"])
        for block in blocks
        if isinstance(block, dict) and "text" in block
    )
    usage = body.get("usage")
    stop_reason = body.get("stopReason")
    return ConverseResult(
        status=response.status_code,
        error_type=None,
        text=text,
        input_tokens=_count(usage, "inputTokens"),
        output_tokens=_count(usage, "outputTokens"),
        stop_reason=stop_reason if isinstance(stop_reason, str) else None,
    )


def converse(
    *,
    key: str,
    region: str,
    model_id: str,
    prompt: str,
    max_tokens: int,
    client: httpx.Client,
    log: Logger,
) -> ConverseResult:
    """Sends one user message. A 4xx is a result (the scope check expects 403s).

    No `temperature` is sent: some models on Bedrock reject it. The key
    goes only into the Authorization header, never into a log line.
    """
    body = {
        "messages": [{"role": "user", "content": [{"text": prompt}]}],
        "inferenceConfig": {"maxTokens": max_tokens},
    }
    try:
        log.info("Calling Bedrock Converse...", model_id=model_id, region=region)
        response = client.post(
            _endpoint(region, model_id),
            json=body,
            headers={"Authorization": f"Bearer {key}"},
        )
        if response.status_code not in _CLIENT_ERRORS:
            response.raise_for_status()
    except httpx.HTTPError as err:
        log.exception("Calling Bedrock Converse failed.", model_id=model_id)
        raise BedrockError(
            f"Converse on {model_id} failed: {type(err).__name__}"
        ) from err
    result = _error(response) if response.is_client_error else _answer(response)
    log.info(
        "Calling Bedrock Converse succeeded.",
        model_id=model_id,
        status=result.status,
        error_type=result.error_type,
        output_tokens=result.output_tokens,
    )
    return result
