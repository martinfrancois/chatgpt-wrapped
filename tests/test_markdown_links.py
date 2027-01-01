import pytest

from extract_chatgpt_markdown import (
    clean_markdown_link_urls,
    format_markdown_link_destination,
    prepare_message_body,
    source_markdown_link,
)


def test_clean_markdown_link_urls_balanced_parens_wikipedia() -> None:
    text = (
        "See [Python](https://en.wikipedia.org/wiki/"
        "Python_(programming_language)?utm_source=chatgpt.com)."
    )
    expected = (
        "See [Python](https://en.wikipedia.org/wiki/"
        "Python_(programming_language))."
    )
    assert clean_markdown_link_urls(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "[Nested](https://example.com/a(b(c))?utm_source=chatgpt.com&keep=1)",
            "[Nested](https://example.com/a(b(c))?keep=1)",
        ),
        (
            "([Wrapped](https://en.wikipedia.org/wiki/Foo_(bar)?fbclid=abc))",
            "([Wrapped](https://en.wikipedia.org/wiki/Foo_(bar)))",
        ),
        (
            "See [One](https://example.com/a_(1)?utm_source=chatgpt.com) "
            "and [Two](https://example.com/b_(2)?gclid=xyz&page=2) (note).",
            "See [One](https://example.com/a_(1)) "
            "and [Two](https://example.com/b_(2)?page=2) (note).",
        ),
        (
            "[Angle](<https://example.com/my page (draft)?utm_source=chatgpt.com&k=1>)",
            "[Angle](<https://example.com/my page (draft)?k=1>)",
        ),
        (
            "[AngleBackslash](<https://example.com/a\\\\b?utm_source=chatgpt.com>)",
            "[AngleBackslash](<https://example.com/a\\\\b>)",
        ),
        (
            "[AngleEscaped](<https://example.com/a\\(b\\)?utm_source=chatgpt.com>)",
            "[AngleEscaped](<https://example.com/a(b)>)",
        ),
        (
            "[Escaped](https://example.com/a\\(b\\)?utm_source=chatgpt.com)",
            "[Escaped](https://example.com/a\\(b\\))",
        ),
        (
            "[Plain](https://example.com/path?utm_source=chatgpt.com)",
            "[Plain](https://example.com/path)",
        ),
    ],
)
def test_clean_markdown_link_urls_cases(text: str, expected: str) -> None:
    assert clean_markdown_link_urls(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "![Img](https://example.com/pic_(1).png?utm_source=chatgpt.com)",
        "[Empty]()",
        "[Unclosed](https://example.com/a_(b?utm_source=chatgpt.com",
        "[Unbalanced](https://example.com/a_(b) (note)",
        "[Title](https://example.com/a?utm_source=chatgpt.com \"title\")",
        "```md\n[Code](https://en.wikipedia.org/wiki/Python_(programming_language)?utm_source=chatgpt.com)\n```",
    ],
)
def test_clean_markdown_link_urls_preserves_unmatched_and_fenced(text: str) -> None:
    assert clean_markdown_link_urls(text) == text


def test_clean_markdown_link_urls_continues_after_unmatched_link() -> None:
    text = (
        "[Broken](https://example.com/a b) "
        "[Valid](https://example.com/c_(d)?utm_source=chatgpt.com)"
    )
    expected = (
        "[Broken](https://example.com/a b) "
        "[Valid](https://example.com/c_(d))"
    )
    assert clean_markdown_link_urls(text) == expected


def test_clean_markdown_link_urls_preserves_clean_angle_destination() -> None:
    text = "[Doc](<https://example.com/a%3Cb) c>)"
    assert clean_markdown_link_urls(text) == text


def test_source_markdown_link_wraps_special_destinations() -> None:
    assert source_markdown_link(
        {
            "title": "Python",
            "url": "https://en.wikipedia.org/wiki/Python_(programming_language)?utm_source=chatgpt.com",
        }
    ) == "[Python](<https://en.wikipedia.org/wiki/Python_(programming_language)>)"

    assert source_markdown_link(
        {
            "title": "Docs",
            "url": "https://example.com/my page?utm_source=chatgpt.com",
        }
    ) == "[Docs](<https://example.com/my page>)"

    assert source_markdown_link(
        {
            "title": "Angles",
            "url": "https://example.com/a<b>c\\d\ne\rf?utm_source=chatgpt.com",
        }
    ) == "[Angles](<https://example.com/a%3Cb%3Ec\\\\def>)"

    assert (
        format_markdown_link_destination("https://example.com/a<b>c\\d\ne\rf")
        == "<https://example.com/a%3Cb%3Ec\\\\d%0Ae%0Df>"
    )

    assert source_markdown_link(
        {
            "title": "Plain",
            "url": "https://example.com/plain?utm_source=chatgpt.com",
        }
    ) == "[Plain](https://example.com/plain)"

    assert source_markdown_link({"title": "Missing"}) is None
    assert format_markdown_link_destination("https://example.com/a\tb") == "<https://example.com/a\tb>"


def test_prepare_message_body_round_trips_citation_with_parens_and_backslash() -> None:
    marker = "\ue200cite\ue202turn0search0\ue201"
    message = {
        "metadata": {
            "content_references": [
                {
                    "type": "webpage",
                    "matched_text": marker,
                    "items": [
                        {
                            "title": "Python",
                            "url": "https://en.wikipedia.org/wiki/Python_(programming_language)?utm_source=chatgpt.com",
                        }
                    ],
                },
                {
                    "type": "webpage",
                    "matched_text": "\ue200cite\ue202turn0search1\ue201",
                    "items": [
                        {
                            "title": "Path",
                            "url": "https://example.com/a\\b(c)?utm_source=chatgpt.com",
                        }
                    ],
                },
            ]
        }
    }
    text = f"Check {marker} and \ue200cite\ue202turn0search1\ue201."
    expected = (
        "Check ([Python](<https://en.wikipedia.org/wiki/Python_(programming_language)>)) "
        "and ([Path](<https://example.com/a\\\\b(c)>))."
    )
    assert prepare_message_body(text, message) == expected
