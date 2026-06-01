from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

import tidyx
from tidyx.cli import app
from tidyx.utils import load_config

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_package_import_exposes_version() -> None:
    assert tidyx.__version__ == "0.1.0"


def test_cli_version_works() -> None:
    result = CliRunner().invoke(app, ["--version"])

    assert result.exit_code == 0
    assert "TidyX 0.1.0" in result.output


def test_python_module_entrypoint_works() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "tidyx", "--version"],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    assert "TidyX 0.1.0" in result.stdout


def test_example_config_loads_successfully() -> None:
    config = load_config(PROJECT_ROOT / "examples" / "sample-config.yml")

    assert config.rules[".pdf"] == "Documents/PDFs"
    assert config.rename.style == "kebab"
    assert "*.tmp" in config.ignore


def test_documented_commands_have_help() -> None:
    runner = CliRunner()

    for command in ("scan", "clean", "history", "undo", "duplicates", "rename", "report"):
        result = runner.invoke(app, [command, "--help"])
        assert result.exit_code == 0
        assert command in result.output
