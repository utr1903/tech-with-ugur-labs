from __future__ import annotations

from app.fetch.readable import clip, html_to_text


def test_html_to_text_drops_scripts_keeps_links() -> None:
    html = """<!doctype html>
    <html><head><title>T</title><style>p{color:red}</style>
    <script>var secret = 1;</script></head>
    <body><noscript>enable js</noscript><svg><text>icon</text></svg>
    <h1>Release   notes</h1>
    <p>Read the <a href="https://example.com/x">changelog</a> now.</p>
    <script>alert(2)</script>
    </body></html>"""

    text = html_to_text(html)

    assert text == "Release notes\nRead the changelog now."


def test_block_elements_become_lines() -> None:
    html = "<ul><li>one</li><li>two</li></ul><div>three<br>four</div>"

    assert html_to_text(html) == "one\ntwo\nthree\nfour"


def test_entities_are_decoded() -> None:
    assert html_to_text("<p>a &amp; b &lt;c&gt;</p>") == "a & b <c>"


def test_non_html_passes_through() -> None:
    body = '{"a": 1,\n  "b": "x < y"}'

    assert html_to_text(body) == body


def test_clip_sets_flag() -> None:
    assert clip("abcdef", 4) == ("abcd", True)
    assert clip("abc", 4) == ("abc", False)
    assert clip("abcd", 4) == ("abcd", False)
