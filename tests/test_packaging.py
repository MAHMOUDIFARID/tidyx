from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

from typer.testing import CliRunner

import tidyx
from tidyx.cli import app
from tidyx.utils import load_config

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_package_import_exposes_version() -> None:
    assert tidyx.__version__ == "0.1.0"


def test_pyproject_distribution_metadata() -> None:
    pyproject = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    assert pyproject["project"]["name"] == "tidyx-cli"
    assert pyproject["project"]["version"] == "0.1.0"
    assert pyproject["project"]["scripts"]["tidyx"] == "tidyx.cli:app"


def test_readme_documents_pipx_install() -> None:
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")

    assert "pipx install tidyx-cli" in readme
    assert "pipx upgrade tidyx-cli" in readme
    assert "pipx uninstall tidyx-cli" in readme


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
