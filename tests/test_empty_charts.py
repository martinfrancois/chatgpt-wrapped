import pytest

import generate_report
import generate_wrapped


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
@pytest.mark.parametrize(
    ("chart", "items", "message"),
    [
        ("bar_chart", [], "No data."),
        ("line_chart", [], "Not enough data."),
        ("line_chart", [("2026-01", 3)], "Not enough data."),
    ],
)
def test_empty_chart_keeps_escaped_title(generator, chart, items, message) -> None:
    markup = getattr(generator, chart)(items, "Links & <code>", "#00AAFF")

    assert markup.startswith("<h3>Links &amp; &lt;code&gt;</h3>")
    assert f">{message}</p>" in markup
