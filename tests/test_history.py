from pathlib import Path

import pytest

from tidyx.history import HistoryError, history_path_for_root, load_history, undo_operation
from tidyx.organizer import clean_directory


def test_history_is_not_written_for_dry_run(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("hello", encoding="utf-8")

    clean_directory(tmp_path, dry_run=True)

    assert not history_path_for_root(tmp_path).exists()


def test_history_is_written_after_real_clean(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("hello", encoding="utf-8")

    result = clean_directory(tmp_path, dry_run=False)
    history = load_history(tmp_path)

    assert result.operation_id is not None
    assert len(history["operations"]) == 1
    operation = history["operations"][0]
    assert operation["operation_id"] == result.operation_id
    assert operation["type"] == "clean"
    assert operation["root_path"] == str(tmp_path.resolve())
    assert operation["moves"] == [
        {
            "category": "Documents",
            "destination_path": str(tmp_path.resolve() / "Documents" / "notes.txt"),
            "file_size": 5,
            "original_path": str(tmp_path.resolve() / "notes.txt"),
        }
    ]


def test_undo_restores_files(tmp_path: Path) -> None:
    original = tmp_path / "notes.txt"
    original.write_text("hello", encoding="utf-8")
    clean_result = clean_directory(tmp_path, dry_run=False)

    undo_result = undo_operation(clean_result.operation_id or "", tmp_path)
    history = load_history(tmp_path)

    assert original.read_text(encoding="utf-8") == "hello"
    assert not (tmp_path / "Documents" / "notes.txt").exists()
    assert len(undo_result.restored) == 1
    assert history["operations"][0]["undone"] is True
    assert history["operations"][1]["type"] == "undo"


def test_undo_does_not_overwrite_conflicts(tmp_path: Path) -> None:
    original = tmp_path / "notes.txt"
    original.write_text("moved", encoding="utf-8")
    clean_result = clean_directory(tmp_path, dry_run=False)
    original.write_text("new file", encoding="utf-8")

    undo_operation(clean_result.operation_id or "", tmp_path)

    assert original.read_text(encoding="utf-8") == "new file"
    assert (tmp_path / "notes (1).txt").read_text(encoding="utf-8") == "moved"


def test_undo_cannot_run_twice(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("hello", encoding="utf-8")
    clean_result = clean_directory(tmp_path, dry_run=False)

    undo_operation(clean_result.operation_id or "", tmp_path)

    with pytest.raises(HistoryError):
        undo_operation(clean_result.operation_id or "", tmp_path)
