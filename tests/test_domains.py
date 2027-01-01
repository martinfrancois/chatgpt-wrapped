from __future__ import annotations

import pytest

import generate_report
import generate_wrapped


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
@pytest.mark.parametrize(
    "text",
    [
        "Use `https://example.com` here",
        "Check **https://example.com**!",
        "Visit https://example.com!",
        "See `https://example.com`/docs",
        "Visit https://example.com…",
        "“https://example.com”",
        "参见 https://example.com。",
        "参见https://example.com。然后继续",
        "**https://example.com**/docs",
        "你看过https://example.com？然后继续",
        "参见https://example.com：请联系me@example.org",
        "“https://example.com.”",
    ],
)
def test_domain_excludes_markdown_and_sentence_punctuation(generator, text: str) -> None:
    urls = generator.URL_RE.findall(text)
    assert [generator.clean_domain(url) for url in urls] == ["example.com"]


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://münchen.example/a", "münchen.example"),
        ("https://उदाहरण.example/a", "उदाहरण.example"),
        ("http://localhost:8080/a", "localhost:8080"),
        ("https://a_b.example.org/x", "a_b.example.org"),
        ("http://[::1]:8080/a", "[::1]:8080"),
        ("https://user@www.example.com:8443?q=https://other.example", "example.com:8443"),
        ("example.com/a", ""),
        ("https://[your-domain]/a", ""),
        ("http://[fe80::1%25eth0]:8080/a", "[fe80::1%25eth0]:8080"),
    ],
)
def test_domain_preserves_host_and_port(generator, url: str, expected: str) -> None:
    assert generator.clean_domain(url) == expected
