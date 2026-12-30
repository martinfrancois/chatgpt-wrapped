from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("module", ["generate_report", "generate_wrapped"])
def test_help_succeeds_when_zoneinfo_data_is_missing(tmp_path: Path, module: str) -> None:
    # Given an environment where ZoneInfo cannot load IANA timezone data
    repo_root = Path(__file__).resolve().parents[1]
    empty_tz = tmp_path / "empty-tz"
    empty_tz.mkdir()
    env = os.environ.copy()
    env["PYTHONTZPATH"] = str(empty_tz)
    # An installed tzdata package would supply the zones, so -S below leaves it out.
    env.pop("PYTHONPATH", None)

    missing = subprocess.run(
        [
            sys.executable,
            "-S",
            "-c",
            "from zoneinfo import ZoneInfo; ZoneInfo('Europe/Zurich')",
        ],
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert missing.returncode != 0
    assert "ZoneInfoNotFoundError" in missing.stderr

    # When either generator is asked for help
    result = subprocess.run(
        [sys.executable, "-S", "-m", module, "--help"],
        cwd=repo_root,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    # Then import succeeds and the CLI help is printed
    assert result.returncode == 0, result.stderr
    assert "--timezone" in result.stdout
