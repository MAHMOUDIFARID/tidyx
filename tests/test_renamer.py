from pathlib import Path

import pytest
from typer.testing import CliRunner

from tidyx.cli import app
from tidyx.history import load_history, undo_operation
from tidyx.renamer import rename_directory


def test_rename_dry_run_does_not_modify_files(tmp_path: Path) -> None:
    source = tmp_path / "My File (FINAL)!!.PDF"
    source.write_text("doc", encoding="utf-8")

    result = rename_directory(tmp_path, dry_run=True)

    assert len(result.moves) == 1
    assert result.moves[0].destination == tmp_path / "my-file-final.pdf"
    assert source.exists()
    assert not (tmp_path / "my-file-final.pdf").exists()


def test_rename_real_mode_changes_filenames_correctly(tmp_path: Path) -> None:
    source = tmp_path / "My File (FINAL)!!.PDF"
    source.write_text("doc", encoding="utf-8")

    result = rename_directory(tmp_path, dry_run=False)

    assert result.operation_id is not None
    assert not source.exists()
    assert (tmp_path / "my-file-final.pdf").read_text(encoding="utf-8") == "doc"
    assert load_history(tmp_path)["operations"][0]["type"] == "rename"


def test_rename_never_overwrites_conflicts(tmp_path: Path) -> None:
    existing = tmp_path / "my-file-final.pdf"
    source = tmp_path / "My File (FINAL)!!.PDF"
    existing.write_text("existing", encoding="utf-8")
    source.write_text("incoming", encoding="utf-8")

    rename_directory(tmp_path, dry_run=False)

    assert existing.read_text(encoding="utf-8") == "existing"
    assert (tmp_path / "my-file-final (1).pdf").read_text(encoding="utf-8") == "incoming"


def test_rename_preserves_extensions_in_lowercase(tmp_path: Path) -> None:
    source = tmp_path / "Quarterly Report.PDF"
    source.write_text("doc", encoding="utf-8")

    rename_directory(tmp_path, dry_run=False)

    assert (tmp_path / "quarterly-report.pdf").exists()


def test_rename_skips_hidden_files_and_symlinks_by_default(tmp_path: Path) -> None:
    hidden = tmp_path / ".Hidden File.TXT"
    hidden.write_text("hidden", encoding="utf-8")
    target = tmp_path / "Target File.TXT"
    target.write_text("target", encoding="utf-8")
    symlink = tmp_path / "Linked File.TXT"

    try:
        symlink.symlink_to(target)
    except OSError:
        rename_directory(tmp_path, dry_run=False)
        assert hidden.exists()
        pytest.skip("Symlink creation is not available in this environment")

    rename_directory(tmp_path, dry_run=False)

    assert hidden.exists()
    assert symlink.is_symlink()
    assert not (tmp_path / "linked-file.txt").exists()


def test_undo_restores_rename_operations(tmp_path: Path) -> None:
    source = tmp_path / "My File.TXT"
    source.write_text("hello", encoding="utf-8")
    result = rename_directory(tmp_path, dry_run=False)

    undo_operation(result.operation_id or "", tmp_path)

    assert source.read_text(encoding="utf-8") == "hello"
    assert not (tmp_path / "my-file.txt").exists()


def test_cli_style_flag_overrides_config_rename_style(tmp_path: Path) -> None:
    config = tmp_path / "config.yml"
    config.write_text("rename:\n  style: snake\n", encoding="utf-8")
    source = tmp_path / "My File.TXT"
    source.write_text("hello", encoding="utf-8")

    result = CliRunner().invoke(
        app,
        ["rename", str(tmp_path), "--config", str(config), "--style", "kebab"],
    )

    assert result.exit_code == 0
    assert (tmp_path / "my-file.txt").exists()
    assert not (tmp_path / "my_file.txt").exists()
