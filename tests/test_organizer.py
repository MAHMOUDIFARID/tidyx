from pathlib import Path

from tidyx.organizer import build_move_plans, clean_directory


def test_dry_run_plans_moves_without_changing_files(tmp_path: Path) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("hello", encoding="utf-8")

    result = clean_directory(tmp_path, dry_run=True)

    assert result.dry_run is True
    assert len(result.moves) == 1
    assert result.moves[0].source == source
    assert result.moves[0].destination == tmp_path / "Documents" / "notes.txt"
    assert source.exists()
    assert not (tmp_path / "Documents").exists()


def test_clean_moves_files_into_category_folders(tmp_path: Path) -> None:
    document = tmp_path / "notes.txt"
    image = tmp_path / "photo.png"
    document.write_text("hello", encoding="utf-8")
    image.write_bytes(b"png")

    result = clean_directory(tmp_path, dry_run=False)

    assert result.dry_run is False
    assert len(result.moves) == 2
    assert not document.exists()
    assert not image.exists()
    assert (tmp_path / "Documents" / "notes.txt").read_text(encoding="utf-8") == "hello"
    assert (tmp_path / "Images" / "photo.png").read_bytes() == b"png"


def test_filename_conflict_gets_numeric_suffix(tmp_path: Path) -> None:
    documents = tmp_path / "Documents"
    documents.mkdir()
    existing = documents / "notes.txt"
    existing.write_text("existing", encoding="utf-8")
    incoming = tmp_path / "notes.txt"
    incoming.write_text("incoming", encoding="utf-8")

    result = clean_directory(tmp_path, dry_run=False)

    destinations = {move.destination for move in result.moves}
    assert tmp_path / "Documents" / "notes (1).txt" in destinations
    assert existing.read_text(encoding="utf-8") == "existing"
    assert (tmp_path / "Documents" / "notes (1).txt").read_text(encoding="utf-8") == "incoming"


def test_multiple_planned_conflicts_get_distinct_suffixes(tmp_path: Path) -> None:
    first = tmp_path / "a" / "same.txt"
    second = tmp_path / "b" / "same.txt"
    first.parent.mkdir()
    second.parent.mkdir()
    first.write_text("first", encoding="utf-8")
    second.write_text("second", encoding="utf-8")

    result = build_move_plans(tmp_path)

    destinations = {move.destination.relative_to(tmp_path) for move in result.moves}
    assert destinations == {
        Path("Documents/same.txt"),
        Path("Documents/same (1).txt"),
    }
