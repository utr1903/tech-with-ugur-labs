"""The `scope` command: the Bedrock key works for one model and no other."""

from __future__ import annotations

import httpx

from app.bedrock.converse import ConverseResult, converse
from app.logging_setup import Logger
from app.settings import Settings, require_bedrock_key
from app.verdict import expect

# A model in the same region the key's identity was never granted.
OTHER_MODEL = "deepseek.v3.2"
_PROMPT = "Reply with the single word: ok"


def _iam_denial(result: ConverseResult) -> bool:
    """A 403 that an identity policy caused, not missing model access.

    An account without access to a model also gets AccessDeniedException;
    only the IAM wording proves the key's policy is what said no.
    """
    return (
        result.status == 403
        and result.error_type == "AccessDeniedException"
        and "not authorized to perform" in result.text
        and "bedrock:InvokeModel" in result.text
    )


def run(settings: Settings, *, client: httpx.Client, log: Logger) -> None:
    """Configured model → 200; another model → 403 from the IAM policy.

    The denial message names the AWS account and the IAM user, so it is
    only inspected, never printed or logged.
    """
    key = require_bedrock_key(settings)

    def call(model_id: str) -> ConverseResult:
        return converse(
            key=key,
            region=settings.region,
            model_id=model_id,
            prompt=_PROMPT,
            max_tokens=20,
            client=client,
            log=log,
        )

    allowed = call(settings.model_id)
    expect(
        allowed.status == 200,
        f"the key can call {settings.model_id}",
        detail=_status(allowed),
    )
    other = call(OTHER_MODEL)
    denied_by_iam = _iam_denial(other)
    expect(
        denied_by_iam,
        f"the key cannot call {OTHER_MODEL}",
        detail=f"{_status(other)}, "
        + (
            "denied by IAM policy"
            if denied_by_iam
            else "denied for another reason (inconclusive)"
        ),
    )


def _status(result: ConverseResult) -> str:
    return f"HTTP {result.status}" + (
        f" {result.error_type}" if result.error_type else ""
    )
