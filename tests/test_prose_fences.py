from __future__ import annotations

import json
from pathlib import Path

import pytest

import generate_report
import generate_wrapped


def _write_conversation(tmp_path: Path, title: str, parts_by_id: dict[str, str]) -> Path:
    example = Path(__file__).resolve().parents[1] / "examples" / "synthetic-export" / "conversations.json"
    conversations = json.loads(example.read_text(encoding="utf-8"))
    conversations[0]["title"] = title
    for node_id, text in parts_by_id.items():
        conversations[0]["mapping"][node_id]["message"]["content"]["parts"] = [text]
    (tmp_path / "conversations.json").write_text(json.dumps(conversations), encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
def test_unclosed_fence_does_not_suppress_later_message_topics(
    generator, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    export_dir = _write_conversation(
        tmp_path,
        "Fence topic test",
        {
            "user-1": "```python\nx = 1",
            "assistant-1": "Let us book a hotel and flight to Zurich.",
            "user-2": "```",
            "assistant-2": "Confirmed.",
        },
    )
    monkeypatch.setattr(generator, "EXPORT", export_dir)

    result = generator.analyze()
    assert result["topics"]["Travel and places"] == 1


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
def test_unclosed_fence_in_title_does_not_suppress_message_topics(
    generator, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    export_dir = _write_conversation(
        tmp_path,
        "```python\nignored = 1",
        {
            "user-1": "Plan a train trip to Basel.",
            "assistant-1": "```",
            "user-2": "Thanks.",
            "assistant-2": "Sure.",
        },
    )
    monkeypatch.setattr(generator, "EXPORT", export_dir)

    result = generator.analyze()
    assert result["topics"]["Travel and places"] == 1


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
def test_inline_triple_backticks_and_nested_fences_in_prose_words(generator) -> None:
    python_string_fence = (
        "```python\n"
        "marker = \"```\"\n"
        "leaked_hotel_token = 1\n"
        "```\n"
        "outside"
    )
    assert generator.prose_words(python_string_fence) == ["outside"]

    info_string_inside_fence = (
        "```python\n"
        "``` leaked_flight_token\n"
        "```\n"
        "outside"
    )
    assert generator.prose_words(info_string_inside_fence) == ["outside"]

    nested_four_backticks = (
        "````md\n"
        "```python\n"
        "leaked_inner_token = 1\n"
        "```\n"
        "still_inside\n"
        "````   \n"
        "outside"
    )
    assert generator.prose_words(nested_four_backticks) == ["outside"]

    longer_closing_fence = (
        "````\n"
        "hidden_token\n"
        "`````\n"
        "visible"
    )
    assert generator.prose_words(longer_closing_fence) == ["visible"]

    tilde_fence = (
        "~~~python\n"
        "```\n"
        "hidden_tilde\n"
        "~~~ info\n"
        "still_hidden\n"
        "~~~\n"
        "shown"
    )
    assert generator.prose_words(tilde_fence) == ["shown"]


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
def test_inline_triple_backtick_line_does_not_open_fence(generator) -> None:
    text = "```inline``` about a hotel\nflight to Zurich"
    tokens = generator.prose_words(text)
    assert {"hotel", "flight", "zurich"}.issubset(tokens)


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
def test_indented_fence_and_crlf_line_endings(generator) -> None:
    text = "  ```python\r\n  hidden_indented = 1\r\n  ```\r\nvisible_after"
    assert generator.prose_words(text) == ["visible_after"]


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
def test_url_with_uppercase_scheme_is_not_prose(generator) -> None:
    assert generator.prose_words("HTTPS://example.org/hotel") == []
