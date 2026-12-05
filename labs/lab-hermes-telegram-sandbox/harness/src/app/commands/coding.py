"""The `coding` command: the agent writes and runs code in its sandbox.

The prompt carries a random nonce, and the answer must be its SHA-256
digest. A model cannot produce that digest without running code, and the
digest must also show up in the output of a code-running tool.
"""

from __future__ import annotations

import hashlib
import secrets

from app.checks.tool_json import tool_text
from app.hermes.client import HermesClient
from app.logging_setup import Logger
from app.verdict import Verdict, expect_all

CODE_TOOLS = frozenset({"terminal", "execute_code"})


def prompt_for(nonce: str) -> str:
    """The task, with the nonce the digest is computed from."""
    return (
        "Write a Python script that prints the SHA-256 hex digest of the UTF-8 "
        f"string `{nonce}`, run it in your terminal, and reply with only the "
        "hex digest."
    )


def run(*, hermes: HermesClient, log: Logger, nonce: str | None = None) -> None:
    """Three assertions: code ran, it printed the digest, the answer is the digest."""
    nonce = nonce or secrets.token_hex(8)
    digest = hashlib.sha256(nonce.encode()).hexdigest()
    log.info("Checking the agent can run code...", nonce=nonce)

    result = hermes.wait_run(hermes.start_run(prompt_for(nonce)))
    code_calls = [c for c in result.tool_calls if c.name in CODE_TOOLS]
    outputs = [
        tool_text(r.content)
        for r in hermes.tool_results(result.run_id)
        if r.name in CODE_TOOLS
    ]
    expect_all(
        [
            Verdict(
                any(not call.error for call in code_calls),
                "the agent ran code with its terminal or execute_code tool",
                f"tool calls: {', '.join(c.name for c in result.tool_calls) or 'none'}",
            ),
            Verdict(
                any(digest in output for output in outputs),
                "the code printed the right digest",
                f"sha256({nonce}) = {digest[:16]}...",
            ),
            Verdict(
                digest in result.output.lower(),
                "the answer is the digest",
                f"answer {result.output.strip()[:80]!r}",
            ),
        ]
    )
    log.info("Checking the agent can run code succeeded.", nonce=nonce)
