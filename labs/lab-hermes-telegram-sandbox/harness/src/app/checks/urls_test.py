from __future__ import annotations

from app.checks.urls import answer_cites_result, extract_urls


def test_extract_urls_strips_markdown() -> None:
    text = (
        "Latest is **v0.23.6**, see [the release](https://github.com/a/b/releases/), "
        "<https://example.com/x>, `https://example.org/y`, "
        "**https://example.net/z**. Also http://EXAMPLE.com/Path."
    )

    assert extract_urls(text) == frozenset(
        {
            "https://github.com/a/b/releases",
            "https://example.com/x",
            "https://example.org/y",
            "https://example.net/z",
            "http://example.com/Path",
        }
    )


def test_extract_urls_reads_json_strings() -> None:
    text = (
        '{"ok": true, "url": "https://a.example/p", "final_url": "https://b.example/"}'
    )

    assert extract_urls(text) == frozenset({"https://a.example/p", "https://b.example"})


def test_extract_urls_none() -> None:
    assert extract_urls("no links, just ftp://x and https:// alone") == frozenset()


def test_answer_cites_result_true_false() -> None:
    tool_texts = ['{"ok": true, "url": "https://github.com/x/y/releases"}']

    assert answer_cites_result("v1.2\nhttps://github.com/x/y/releases/", tool_texts)
    assert not answer_cites_result("v1.2\nhttps://github.com/x/z", tool_texts)
    assert not answer_cites_result("v1.2, no link", tool_texts)
    assert not answer_cites_result("https://github.com/x/y/releases", [])
