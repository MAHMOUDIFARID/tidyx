from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from tidyx.cli import app
from tidyx.reporter import build_storage_report


def test_report_returns_correct_file_count_and_size(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "a.txt").write_text("abc", encoding="utf-8")
    (docs / "b.jpg").write_bytes(b"12345")

    report = build_storage_report(tmp_path)

    assert report.total_files == 2
    assert report.total_size == 8
    assert report.folder_count == 1
    assert report.largest_file is not None
    assert report.largest_file.path == docs / "b.jpg"
    assert report.most_common_category in {"Documents", "Images"}


def test_report_json_returns_valid_json(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("abc", encoding="utf-8")

    result = CliRunner().invoke(app, ["report", str(tmp_path), "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload["total_files"] == 1
    assert payload["total_size"] == 3
    assert payload["categories"]
