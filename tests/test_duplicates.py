from pathlib import Path

import pytest

from tidyx.duplicates import find_duplicates


def test_duplicate_detection_finds_identical_content(tmp_path: Path) -> None:
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("same content", encoding="utf-8")
    second.write_text("same content", encoding="utf-8")

    groups = find_duplicates(tmp_path)

    assert len(groups) == 1
    assert {file.path for file in groups[0].files} == {first, second}
    assert len(groups[0].sha256) == 64


def test_duplicate_detection_ignores_same_name_with_different_content(tmp_path: Path) -> None:
    first_dir = tmp_path / "one"
    second_dir = tmp_path / "two"
    first_dir.mkdir()
    second_dir.mkdir()
    (first_dir / "same.txt").write_text("abcd", encoding="utf-8")
    (second_dir / "same.txt").write_text("wxyz", encoding="utf-8")

    groups = find_duplicates(tmp_path)

    assert groups == []


def test_duplicate_command_skips_hidden_files_and_symlinks_by_default(tmp_path: Path) -> None:
    visible = tmp_path / "visible.txt"
    hidden = tmp_path / ".hidden.txt"
    symlink = tmp_path / "linked.txt"
    visible.write_text("same", encoding="utf-8")
    hidden.write_text("same", encoding="utf-8")

    try:
        symlink.symlink_to(visible)
    except OSError:
        groups = find_duplicates(tmp_path)
        assert groups == []
        pytest.skip("Symlink creation is not available in this environment")

    groups = find_duplicates(tmp_path)

    assert groups == []
