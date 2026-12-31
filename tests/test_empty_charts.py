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


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
@pytest.mark.parametrize("maximum", [0, 1, 2, 3, 4, 5, 7, 100])
def test_count_ticks_are_distinct_integers(generator, maximum):
    ticks = generator.nice_ticks(maximum)
    assert ticks[0] == 0 and ticks[-1] >= maximum
    assert all(t == int(t) for t in ticks)
    assert all(a < b for a, b in zip(ticks, ticks[1:]))
