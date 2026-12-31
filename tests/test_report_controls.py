from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import generate_report
import generate_wrapped


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
def test_keyword_labels_show_keyboard_focus(generator, monkeypatch: pytest.MonkeyPatch) -> None:
    example = Path(__file__).resolve().parents[1] / "examples" / "synthetic-export"
    monkeypatch.setattr(generator, "EXPORT", example)
    monkeypatch.setattr(generator, "TZ", ZoneInfo("UTC"))
    document = generator.build_html(generator.analyze())

    assert 'class="tab-controls" role="group" aria-label="Keyword source"' in document
    assert 'aria-owns="kw-mixed kw-user kw-assistant"' in document
    for source in ("mixed", "user", "assistant"):
        assert f'<label for="kw-{source}">' in document
        selector = f"#kw-{source}:focus-visible~.tab-controls label[for=kw-{source}]"
        assert selector in document
        rule = document.split(selector, 1)[1].split("}", 1)[0]
        assert "outline:3px solid" in rule

    if generator is generate_report:
        assert 'class="year-controls" role="group" aria-label="Choose year"' in document
