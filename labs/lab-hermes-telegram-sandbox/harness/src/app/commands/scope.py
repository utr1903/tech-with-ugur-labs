"""The `scope` command: the Bedrock key works for one model and no other."""

from __future__ import annotations

import httpx

from app.bedrock.converse import converse
from app.logging_setup import Logger
from app.settings import Settings, require_bedrock_key
from app.verdict import expect

# A model in the same region the key's identity was never granted.
OTHER_MODEL = "deepseek.v3.2"
_PROMPT = "Reply with the single word: ok"


def run(settings: Settings, *, client: httpx.Client, log: Logger) -> None:
    """Configured model → 200; any other model → 403 AccessDeniedException.

    Only status and error type are printed: the denial message names the
    AWS account and the IAM user.
    """
    key = require_bedrock_key(settings)

    def call(model_id: str) -> tuple[int, str | None]:
        result = converse(
            key=key,
            region=settings.region,
            model_id=model_id,
            prompt=_PROMPT,
            max_tokens=20,
            client=client,
            log=log,
        )
        return result.status, result.error_type

    status, error_type = call(settings.model_id)
    expect(
        status == 200,
        f"the key can call {settings.model_id}",
        detail=f"HTTP {status}" + (f" {error_type}" if error_type else ""),
    )
    status, error_type = call(OTHER_MODEL)
    expect(
        status == 403 and error_type == "AccessDeniedException",
        f"the key cannot call {OTHER_MODEL}",
        detail=f"HTTP {status}" + (f" {error_type}" if error_type else ""),
    )
