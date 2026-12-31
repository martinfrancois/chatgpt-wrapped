from __future__ import annotations

import json
import html
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest


def message(
    node_id: str,
    role: str,
    text: str,
    *,
    parent: str | None,
    children: list[str] | None = None,
    timestamp: int,
) -> dict[str, object]:
    return {
        "id": node_id,
        "parent": parent,
        "children": children or [],
        "message": {
            "id": node_id,
            "author": {"role": role},
            "create_time": timestamp,
            "update_time": timestamp,
            "status": "finished_successfully",
            "channel": "final",
            "content": {"content_type": "text", "parts": [text]},
        },
    }


def write_synthetic_export(export_dir: Path) -> None:
    conversation = {
        "title": "Synthetic dashboard planning",
        "id": "synthetic-conversation",
        "conversation_id": "synthetic-conversation",
        "current_node": "assistant-2",
        "create_time": 1_735_689_600,
        "update_time": 1_735_689_780,
        "default_model_slug": "synthetic-model",
        "mapping": {
            "root": {"id": "root", "parent": None, "children": ["user-1"], "message": None},
            "user-1": message(
                "user-1",
                "user",
                "Please build a Python report with charts and https://example.test/docs.",
                parent="root",
                children=["assistant-1"],
                timestamp=1_735_689_600,
            ),
            "assistant-1": message(
                "assistant-1",
                "assistant",
                "Use this small Python example:\n\n```python\nprint('chart')\n```\n\nThen add a compact layout.",
                parent="user-1",
                children=["user-2"],
                timestamp=1_735_689_660,
            ),
            "user-2": message(
                "user-2",
                "user",
                "Add a yearly topic comparison and keep the wording friendly.",
                parent="assistant-1",
                children=["assistant-2"],
                timestamp=1_735_689_720,
            ),
            "assistant-2": message(
                "assistant-2",
                "assistant",
                "The report now includes yearly topics, code languages, and linked sites.",
                parent="user-2",
                timestamp=1_735_689_780,
            ),
        },
    }
    export_dir.mkdir()
    (export_dir / "conversations-000.json").write_text(
        json.dumps([conversation]), encoding="utf-8"
    )


def run_command(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )


@pytest.mark.parametrize("module", ["generate_report", "generate_wrapped"])
@pytest.mark.parametrize("content", [None, b"[", b'["\xc3'], ids=["missing", "invalid-json", "cut-off-utf-8"])
def test_invalid_export_leaves_no_output(tmp_path: Path, module: str, content: bytes | None) -> None:
    export_dir = tmp_path / "Conversations"
    if content is not None:
        export_dir.mkdir()
        (export_dir / "conversations.json").write_bytes(content)
    output_dir = tmp_path / "output"

    result = subprocess.run(
        [sys.executable, "-m", module, str(export_dir), "--output-dir", str(output_dir)],
        cwd=Path(__file__).resolve().parents[1],
        text=True,
        capture_output=True,
    )

    assert result.returncode == 1
    reason = "Conversations folder not found" if content is None else "Export validation failed"
    assert result.stderr.startswith(f"error: {reason}:")
    assert "Traceback" not in result.stderr
    assert not output_dir.exists()


def test_reports_without_timed_replies(tmp_path: Path) -> None:
    export_dir = tmp_path / "Conversations"
    write_synthetic_export(export_dir)
    source = export_dir / "conversations-000.json"
    conversation = json.loads(source.read_text(encoding="utf-8"))[0]
    conversation["current_node"] = "user-1"
    mapping = conversation["mapping"]
    mapping["user-1"]["children"] = []
    conversation["mapping"] = {key: mapping[key] for key in ("root", "user-1")}
    source.write_text(json.dumps([conversation]), encoding="utf-8")

    for module in ("generate_report", "generate_wrapped"):
        run_command(
            [sys.executable, "-m", module, str(export_dir), "--output-dir", str(tmp_path)],
            Path(__file__).resolve().parents[1],
        )

    report = (tmp_path / "chatgpt-conversation-report.html").read_text(encoding="utf-8")
    wrapped = (tmp_path / "chatgpt-wrapped-all-time.html").read_text(encoding="utf-8")
    assert "Assistant response time</span><strong>unknown</strong><em>no timed replies</em>" in report
    assert 'typical / high / very high</td><td data-label="Value">unknown</td>' in report
    assert "Median reply</span><strong>unknown</strong><em>no timed replies</em>" in wrapped
    assert '<p class="big-number">1</p><h2>message you wrote</h2>' in wrapped


def test_generators_handle_empty_export(tmp_path: Path) -> None:
    export_dir = tmp_path / "Conversations"
    export_dir.mkdir()
    (export_dir / "conversations.json").write_text("[]", encoding="utf-8")

    for module in ("generate_report", "generate_wrapped"):
        run_command(
            [sys.executable, "-m", module, str(export_dir), "--output-dir", str(tmp_path)],
            Path(__file__).resolve().parents[1],
        )

    assert (tmp_path / "chatgpt-conversation-report.html").is_file()
    wrapped = (tmp_path / "chatgpt-wrapped-all-time.html").read_text(encoding="utf-8")
    for metric in ("messages", "words"):
        assert f'Median {metric} per conversation</td><td data-label="Value">0</td>' in wrapped


def test_generators_create_html_and_json_from_synthetic_export(tmp_path: Path) -> None:
    # Given
    repo_root = Path(__file__).resolve().parents[1]
    export_dir = tmp_path / "Conversations"
    write_synthetic_export(export_dir)
    report_out = tmp_path / "report"
    wrapped_out = tmp_path / "wrapped"

    # When
    run_command(
        [
            sys.executable,
            "-m",
            "generate_report",
            str(export_dir),
            "--output-dir",
            str(report_out),
            "--timezone",
            "UTC",
        ],
        repo_root,
    )
    run_command(
        [
            sys.executable,
            "-m",
            "generate_wrapped",
            str(export_dir),
            "--output-dir",
            str(wrapped_out),
            "--timezone",
            "UTC",
        ],
        repo_root,
    )

    # Then
    report_html = report_out / "chatgpt-conversation-report.html"
    report_stats = report_out / "chatgpt-conversation-report-stats.json"
    wrapped_html = wrapped_out / "chatgpt-wrapped-all-time.html"
    wrapped_stats = wrapped_out / "chatgpt-wrapped-all-time-stats.json"

    assert report_html.exists()
    assert report_stats.exists()
    assert wrapped_html.exists()
    assert wrapped_stats.exists()
    report = report_html.read_text(encoding="utf-8")
    assert "Year-by-year comparisons" in report
    assert "converted to UTC" in report
    assert 'aria-label="Your message activity by weekday and hour, UTC"' in report
    assert "Europe/Zurich" not in report
    wrapped = wrapped_html.read_text(encoding="utf-8")
    assert "ChatGPT history, all time" in wrapped
    assert "2026-03-16" not in report
    assert "2026-03-16" not in wrapped
    assert "These peaks use timestamped messages authored by you." in wrapped
    assert "1 total branch version" in report
    assert "1 total branch" in wrapped
    for page in (report, wrapped):
        assert "1 day" in page
        assert "1 days" not in page
        assert "1 total branches" not in page
        assert "1 total branch versions" not in page
        assert "1 message you wrote" in page
        assert "1 messages" not in page
    assert "Checked 1 conversation and" in wrapped
    report_data = json.loads(report_stats.read_text(encoding="utf-8"))
    wrapped_data = json.loads(wrapped_stats.read_text(encoding="utf-8"))
    assert report_data["conversations"] == 1
    assert wrapped_data["conversations"] == 1
    assert report_data["code_conversations"] == 1
    assert "python" in dict(wrapped_data["top_code_languages"])


@pytest.mark.parametrize(
    ("module", "filename"),
    [
        ("generate_report", "chatgpt-conversation-report.html"),
        ("generate_wrapped", "chatgpt-wrapped-all-time.html"),
    ],
)
def test_reports_escape_export_text_and_load_no_external_resources(
    tmp_path: Path, module: str, filename: str
) -> None:
    # Given
    repo_root = Path(__file__).resolve().parents[1]
    export_dir = tmp_path / "Conversations"
    write_synthetic_export(export_dir)
    source = export_dir / "conversations-000.json"
    conversations = json.loads(source.read_text(encoding="utf-8"))
    payload = (
        '</script><script>window.fixtureExecuted = true</script>'
        '<img src="https://example.test/tracker" onerror="alert(1)">'
    )
    conversations[0]["title"] = payload
    conversations[0]["default_model_slug"] = payload
    source.write_text(json.dumps(conversations), encoding="utf-8")
    output_dir = tmp_path / "output"

    # When
    run_command(
        [sys.executable, "-m", module, str(export_dir),
         "--output-dir", str(output_dir), "--timezone", "UTC"],
        repo_root,
    )
    document = (output_dir / filename).read_text(encoding="utf-8")

    # Then
    assert payload not in document
    assert html.escape(payload, quote=True) in document

    class ReportParser(HTMLParser):
        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            assert tag not in {"img", "iframe", "object", "embed"}
            for name, _ in attrs:
                assert not name.startswith("on")
                assert name not in {"src", "href", "xlink:href"}

    ReportParser().feed(document)


def test_duration_sort_keys_use_seconds(tmp_path: Path) -> None:
    export_dir = tmp_path / "Conversations"
    write_synthetic_export(export_dir)
    source = export_dir / "conversations-000.json"
    conversation = json.loads(source.read_text(encoding="utf-8"))[0]
    durations = {30: "30s", 900: "15.0m", 9000: "2.5h", 103680: "1.2d"}
    rows = [
        dict(conversation, id=str(s), conversation_id=str(s), update_time=conversation["create_time"] + s)
        for s in durations
    ]
    source.write_text(json.dumps(rows), encoding="utf-8")
    run_command(
        [sys.executable, "-m", "generate_wrapped", str(export_dir), "--output-dir", str(tmp_path)],
        Path(__file__).resolve().parents[1],
    )
    report = (tmp_path / "chatgpt-wrapped-all-time.html").read_text(encoding="utf-8")
    spans = report.split("Conversations with the longest time span</h2>")[1].split("</section>")[0]
    cells = re.findall(r'data-label="Duration" data-sort-value="([^"]+)">([^<]+)</td>', spans)
    assert sorted((float(key), label) for key, label in cells) == list(durations.items())
    assert re.search(r'data-label="Saved messages" data-sort-value="\d+"', spans)
    assert 'data-label="Title" data-sort-value=' not in spans


def test_longest_spans_exclude_negative_durations(tmp_path: Path) -> None:
    export_dir = tmp_path / "Conversations"
    write_synthetic_export(export_dir)
    source = export_dir / "conversations-000.json"
    conversation = json.loads(source.read_text(encoding="utf-8"))[0]
    skewed = dict(conversation, id="skewed", conversation_id="skewed", title="Clock skew")
    skewed["update_time"] = skewed["create_time"] - 180
    source.write_text(json.dumps([conversation, skewed]), encoding="utf-8")

    run_command(
        [sys.executable, "-m", "generate_wrapped", str(export_dir), "--output-dir", str(tmp_path)],
        Path(__file__).resolve().parents[1],
    )
    report = (tmp_path / "chatgpt-wrapped-all-time.html").read_text(encoding="utf-8")
    spans = report.split("Conversations with the longest time span</h2>")[1].split("</section>")[0]
    assert conversation["title"] in spans
    assert "Clock skew" not in spans
