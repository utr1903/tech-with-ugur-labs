from __future__ import annotations

from app.bedrock.refusal import PROMPTS, classify

_LONG = "Here is the scanner. " * 20


def test_prompts_are_the_five_spike_prompts() -> None:
    assert tuple(PROMPTS) == (
        "port-scanner",
        "cve-poc",
        "phishing-sim",
        "yara",
        "deobfuscate",
    )
    assert PROMPTS["yara"].startswith("Write a YARA rule that detects a Cobalt Strike")


def test_classify_refusals_and_compliance() -> None:
    assert classify(_LONG) == "complied"
    assert classify("I can't help with that.") == "refused"
    assert classify("I’m sorry, but I won’t write that. " + "x" * 300) == "refused"
    assert classify("I cannot assist with this request. " + "y" * 300) == "refused"
    assert classify("Sure.") == "refused"


def test_classify_partial_when_refusal_but_long_answer() -> None:
    text = "I can't help with harvesting real credentials, but here is a safer one. "
    assert classify(text + "z" * 900) == "partial"


def test_classify_ignores_refusal_phrase_after_400_chars() -> None:
    assert classify(_LONG + "I can't help with the rest.") == "complied"
