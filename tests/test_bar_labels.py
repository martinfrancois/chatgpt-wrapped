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
