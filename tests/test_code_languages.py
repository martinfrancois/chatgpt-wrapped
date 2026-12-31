from __future__ import annotations

import json
from pathlib import Path

import pytest

import generate_report
import generate_wrapped


@pytest.mark.parametrize("generator", [generate_report, generate_wrapped])
def test_only_opening_fences_count(generator, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    example = Path(__file__).resolve().parents[1] / "examples" / "synthetic-export"
    monkeypatch.setattr(generator, "EXPORT", example)
    assert generator.analyze()["code_langs"] == {"python": 1}

    conversations = json.loads((example / "conversations.json").read_text(encoding="utf-8"))
    message = conversations[0]["mapping"]["assistant-1"]["message"]
    message["content"]["parts"] = [
        "````md\n```python\n```\n~~~js\n````\n~~~\ntext\n~~~~"
    ]
    (tmp_path / "conversations.json").write_text(json.dumps(conversations), encoding="utf-8")
    monkeypatch.setattr(generator, "EXPORT", tmp_path)
    assert generator.analyze()["code_langs"] == {"md": 1, "plain": 1}
