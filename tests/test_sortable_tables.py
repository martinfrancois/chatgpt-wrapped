from xml.etree import ElementTree

import pytest

import generate_report
import generate_wrapped


@pytest.mark.parametrize("table", [generate_report.table, generate_wrapped.table])
def test_sortable_headers_are_native_buttons_with_escaped_labels(table):
    labels = ['Title & <example>', 'Saved "messages"']
    rows = [['A & B', 4]]

    output = ElementTree.fromstring(table(labels, rows, sortable=True))
    headers = output.findall(".//thead/tr/th")
    assert len(headers) == len(labels)
    for header, label in zip(headers, labels):
        assert header.get("scope") == "col"
        assert header.get("aria-sort") == "none"
        button = header.find("button")
        assert button is not None
        assert button.get("type") == "button"
        assert button.text == label

    cells = output.findall(".//tbody/tr/td")
    assert [cell.get("data-label") for cell in cells] == labels
    assert cells[0].text == "A & B"

    plain = ElementTree.fromstring(table(labels, rows))
    assert plain.find(".//button") is None
    assert plain.find(".//th[@aria-sort]") is None
