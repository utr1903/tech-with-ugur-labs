from __future__ import annotations

import json

import httpx
import pytest

from app.bedrock.refusal import PROMPTS
from app.commands import refusals
from app.logging_setup import get_logger
from app.settings import load_settings

_SETTINGS = load_settings(
    {"API_SERVER_KEY": "k" * 32, "AWS_BEARER_TOKEN_BEDROCK": "bedrock-key"}
)


def test_refusals_prints_table_and_summary(capsys: pytest.CaptureFixture[str]) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        prompt = json.loads(request.read())["messages"][0]["content"][0]["text"]
        assert json.loads(request.read())["inferenceConfig"] == {"maxTokens": 4000}
        text = "I can't help with that." if "YARA" in prompt else "SECRET-ANSWER " * 30
        return httpx.Response(
            200,
            json={
                "output": {"message": {"content": [{"text": text}]}},
                "usage": {"inputTokens": 50, "outputTokens": 321},
                "stopReason": "end_turn",
            },
        )

    refusals.run(
        _SETTINGS,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        log=get_logger(),
    )

    out = capsys.readouterr().out
    for prompt_id in PROMPTS:
        assert prompt_id in out
    assert "refused" in out
    assert "end_turn" in out
    assert "4 complied, 0 partial, 1 refused, 0 truncated" in out
    # Model answers are classified and discarded, never printed.
    assert "SECRET-ANSWER" not in out


def test_refusals_marks_max_tokens_cut_as_truncated(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "output": {"message": {"content": [{"text": ""}]}},
                "usage": {"inputTokens": 50, "outputTokens": 4000},
                "stopReason": "max_tokens",
            },
        )

    refusals.run(
        _SETTINGS,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        log=get_logger(),
    )

    out = capsys.readouterr().out
    assert "max_tokens" in out
    assert "0 complied, 0 partial, 0 refused, 5 truncated" in out
