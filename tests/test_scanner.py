from pathlib import Path

import pytest

from tidyx.scanner import scan_directory
from tidyx.utils import InvalidPathError


def test_scan_counts_files_by_category(tmp_path: Path) -> None:
    (tmp_path / "report.pdf").write_text("doc", encoding="utf-8")
    (tmp_path / "photo.jpg").write_bytes(b"image")
    (tmp_path / "mystery.thing").write_text("unknown", encoding="utf-8")
    (tmp_path / ".secret.txt").write_text("hidden", encoding="utf-8")

    result = scan_directory(tmp_path)

    assert result.total_files == 3
    assert result.total_size == len("doc") + len(b"image") + len("unknown")
    assert result.counts_by_category["Documents"] == 1
    assert result.counts_by_category["Images"] == 1
    assert result.counts_by_category["Unknown"] == 1
    assert tmp_path / ".secret.txt" in result.skipped


def test_scan_rejects_missing_path(tmp_path: Path) -> None:
    with pytest.raises(InvalidPathError):
        scan_directory(tmp_path / "missing")
