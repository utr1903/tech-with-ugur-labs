from __future__ import annotations

from app.checks.probe import ProbeLine, evaluate, parse_probe


def test_parse_probe_ignores_noise() -> None:
    text = "\n".join(
        [
            "$ sh /opt/lab/probe.sh",
            '{"check": "no_docker_socket", "ok": true, "detail": "none"}',
            "not json {",
            '{"check": "lan_unreachable", "ok": null, "detail": "skipped"}',
            '{"check": "metadata_unreachable", "ok": false, "detail": "connected"}',
            '{"check": "weird", "ok": "true", "detail": "string ok"}',
            '{"no": "check"}',
            "[1, 2]",
            "",
        ]
    )

    assert parse_probe(text) == (
        ProbeLine("no_docker_socket", True, "none"),
        ProbeLine("lan_unreachable", None, "skipped"),
        ProbeLine("metadata_unreachable", False, "connected"),
    )


def test_evaluate_null_not_failure_missing_is() -> None:
    lines = (
        ProbeLine("a", True, ""),
        ProbeLine("dns", None, "informational"),
        ProbeLine("skipped_but_required", None, "skipped: PROBE_PORT not set"),
    )

    assert evaluate(lines, required={"a"}) == []
    assert evaluate(lines, required={"a", "b"}) == ["b"]
    # A required check that only came back skipped proved nothing.
    assert evaluate(lines, required={"a", "skipped_but_required"}) == [
        "skipped_but_required"
    ]


def test_evaluate_any_false_fails_even_if_not_required() -> None:
    lines = (ProbeLine("a", True, ""), ProbeLine("extra", False, "leaked"))

    assert evaluate(lines, required={"a"}) == ["extra"]


def test_evaluate_duplicate_with_one_false_fails() -> None:
    lines = (ProbeLine("a", True, ""), ProbeLine("a", False, "second run leaked"))

    assert evaluate(lines, required={"a"}) == ["a"]
