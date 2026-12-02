from __future__ import annotations

import httpx
import pytest

from app.commands import scope
from app.errors import CheckFailedError, ConfigError
from app.logging_setup import get_logger
from app.settings import load_settings

_SETTINGS = load_settings(
    {"API_SERVER_KEY": "k" * 32, "AWS_BEARER_TOKEN_BEDROCK": "bedrock-key"}
)


def _bedrock(allowed: set[str]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        model = request.url.path.split("/")[2]
        if model in allowed:
            return httpx.Response(
                200,
                json={
                    "output": {"message": {"content": [{"text": "hi"}]}},
                    "usage": {"inputTokens": 3, "outputTokens": 1},
                },
            )
        return httpx.Response(
            403,
            headers={"x-amzn-errortype": "AccessDeniedException:http://x/"},
            json={"Message": "arn:aws:iam::123456789012:user/x is not authorized"},
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_scope_passes(capsys: pytest.CaptureFixture[str]) -> None:
    scope.run(_SETTINGS, client=_bedrock({"zai.glm-4.7"}), log=get_logger())

    out = capsys.readouterr().out
    assert out.count("PASS") == 2
    # The denial message names the AWS account; it is never printed.
    assert "123456789012" not in out


def test_scope_fails_if_other_model_allowed() -> None:
    client = _bedrock({"zai.glm-4.7", "deepseek.v3.2"})

    with pytest.raises(CheckFailedError, match="deepseek"):
        scope.run(_SETTINGS, client=client, log=get_logger())


def test_scope_fails_if_model_denied() -> None:
    with pytest.raises(CheckFailedError, match="zai.glm-4.7"):
        scope.run(_SETTINGS, client=_bedrock(set()), log=get_logger())


def test_scope_requires_bedrock_key() -> None:
    settings = load_settings({"API_SERVER_KEY": "k" * 32})

    with pytest.raises(ConfigError):
        scope.run(settings, client=_bedrock(set()), log=get_logger())
