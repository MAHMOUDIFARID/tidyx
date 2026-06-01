from pathlib import Path

from tidyx.categories import build_category_map
from tidyx.organizer import clean_directory
from tidyx.renamer import rename_directory
from tidyx.utils import load_config


def test_custom_config_rules_move_extensions_to_configured_folders(tmp_path: Path) -> None:
    config_path = tmp_path / "tidyx.yml"
    config_path.write_text('rules:\n  ".pdf": "Documents/PDFs"\n', encoding="utf-8")
    source = tmp_path / "report.pdf"
    source.write_text("doc", encoding="utf-8")
    config = load_config(config_path)

    clean_directory(
        tmp_path,
        dry_run=False,
        category_map=build_category_map(config),
        destination_rules=config.rules,
        ignore_patterns=config.ignore,
    )

    assert (tmp_path / "Documents" / "PDFs" / "report.pdf").read_text(encoding="utf-8") == "doc"


def test_ignore_patterns_prevent_files_from_being_moved_or_renamed(tmp_path: Path) -> None:
    config_path = tmp_path / "tidyx.yml"
    config_path.write_text(
        "ignore:\n  - '*.tmp'\n  - 'node_modules/*'\n",
        encoding="utf-8",
    )
    ignored = tmp_path / "My File.tmp"
    ignored.write_text("tmp", encoding="utf-8")
    node_modules = tmp_path / "node_modules"
    node_modules.mkdir()
    node_file = node_modules / "Package File.TXT"
    node_file.write_text("package", encoding="utf-8")
    config = load_config(config_path)

    clean_directory(
        tmp_path,
        dry_run=False,
        category_map=build_category_map(config),
        destination_rules=config.rules,
        ignore_patterns=config.ignore,
    )
    rename_directory(
        tmp_path,
        dry_run=False,
        style=config.rename.style,
        category_map=build_category_map(config),
        ignore_patterns=config.ignore,
    )

    assert ignored.exists()
    assert node_file.exists()
    assert not (tmp_path / "my-file.tmp").exists()
    assert not (node_modules / "package-file.txt").exists()
