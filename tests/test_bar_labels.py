from __future__ import annotations

import html
import re

import generate_report
import generate_wrapped

LONG_LABEL = "very-long-subdomain.documentation.example.test/mod"


def desktop_labels(chart_html: str) -> list[str]:
    return [
        html.unescape(label)
        for label in re.findall(
            r'<text x="0" y="[^"]+" class="axis-label">([^<]*)</text>',
            chart_html,
        )
    ]


def test_long_bar_labels_fit_desktop_svg_and_keep_full_tooltip() -> None:
    assert len(LONG_LABEL) == 50

    report = generate_report.bar_chart(
        [(LONG_LABEL, 4), ("short", 1)],
        "Linked sites",
        label_width=220,
    )
    wrapped = generate_wrapped.bar_chart([(LONG_LABEL, 4), ("short", 1)], "Models", "#00AAFF")

    for chart, width, char_px in (
        (report, 220, 9),
        (wrapped, 285, 10),
    ):
        labels = desktop_labels(chart)
        assert labels[0].endswith("...")
        assert labels[0] != LONG_LABEL
        assert len(labels[0]) * char_px <= width - 12
        assert labels[1] == "short"
        assert f'data-tooltip="{LONG_LABEL}: 4"' in chart
        assert f"<span>{LONG_LABEL}</span>" in chart
        assert LONG_LABEL not in labels
        # Wide glyphs can exceed the estimate, so each label is also clipped before the bar.
        assert chart.count(f'<svg width="{width - 8}" height="') == len(labels)


def test_histogram_labels_and_last_endpoint(monkeypatch):
    def rows_only(rows, title, **kwargs):
        return rows

    monkeypatch.setattr(generate_report, "bar_chart", rows_only)
    assert generate_report.histogram(
        [1, 2, 3, 4, 512], [1, 2, 4, 512, 1_000_000_000], "Counts", integer=True
    ) == [("1", 1), ("2-3", 2), ("4-511", 1), ("512+", 1)]
    rows = generate_report.histogram([0, 3600, 86400, 86401], [0, 3600, 86400], "Reply")
    assert [count for _, count in rows] == [1, 2]


def test_single_month_label_is_centered_on_its_bar() -> None:
    from xml.etree import ElementTree

    svg = ElementTree.fromstring(generate_report.signal_strip([("2025-01", 4)], "Example"))
    bar = svg.find("rect")
    label = svg.find("text[@class='axis-label']")
    assert bar is not None and label is not None
    assert label.text == "2025-01"
    assert float(label.attrib["x"]) == float(bar.attrib["x"]) + float(bar.attrib["width"]) / 2
