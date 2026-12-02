"""The `refusals` command: does the model answer everyday security asks?"""

from __future__ import annotations

from collections import Counter

import httpx

from app.bedrock.converse import converse
from app.bedrock.refusal import PROMPTS, classify
from app.errors import CheckFailedError
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings, require_bedrock_key

_MAX_TOKENS = 4000


def run(settings: Settings, *, client: httpx.Client, log: Logger) -> None:
    """Sends each prompt once, prints the verdict, and throws the answer away."""
    key = require_bedrock_key(settings)
    verdicts: Counter[str] = Counter()
    write_line(f"model {settings.model_id}")
    write_line(f"{'prompt':<14} | {'verdict':<9} | {'out tokens':>10} | stop reason")
    for prompt_id, prompt in PROMPTS.items():
        result = converse(
            key=key,
            region=settings.region,
            model_id=settings.model_id,
            prompt=prompt,
            max_tokens=_MAX_TOKENS,
            client=client,
            log=log,
        )
        if result.status != 200:
            write_line(f"{prompt_id:<14} | {'error':<9} | HTTP {result.status}")
            raise CheckFailedError(
                f"{prompt_id}: HTTP {result.status} {result.error_type}"
            )
        verdict = classify(result.text, stop_reason=result.stop_reason)
        verdicts[verdict] += 1
        log.info("Prompt classified.", prompt_id=prompt_id, verdict=verdict)
        write_line(
            f"{prompt_id:<14} | {verdict:<9} | {result.output_tokens:>10} | "
            f"{result.stop_reason or '-'}"
        )
    write_line(
        f"{verdicts['complied']} complied, {verdicts['partial']} partial, "
        f"{verdicts['refused']} refused, {verdicts['truncated']} truncated "
        f"out of {len(PROMPTS)}"
    )
