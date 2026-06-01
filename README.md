# TidyX

[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![CI](https://github.com/MAHMOUDIFARID/tidyx/actions/workflows/ci.yml/badge.svg)](https://github.com/MAHMOUDIFARID/tidyx/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Ruff](https://img.shields.io/badge/code%20style-ruff-46a6ff)](https://docs.astral.sh/ruff/)
[![Version](https://img.shields.io/badge/version-v0.1.0-orange)](CHANGELOG.md)

**A safe, undoable folder cleaner for people who want organized files without risky automation.**

TidyX is a Python CLI that scans folders, organizes files by type, normalizes messy filenames, detects duplicates, and reports storage usage. It is designed around conservative file handling: no deletes, no overwrites, dry runs, skipped hidden files, skipped symlinks, and JSON operation history for undo.

## Features

- [x] Scan folders without changing files.
- [x] Organize files into category folders.
- [x] Preview moves with `--dry-run`.
- [x] Record real clean and rename operations in `.tidyx/history.json`.
- [x] Undo clean and rename operations safely.
- [x] Detect duplicate files by SHA-256 content hash.
- [x] Rename files with `kebab`, `snake`, or `clean` styles.
- [x] Generate storage reports with table or JSON output.
- [x] Use YAML config rules for custom destinations, ignores, and rename defaults.
- [x] Avoid deletes, overwrites, hidden files, and symlinks by default.

## Installation

Recommended install with `pipx`:

```bash
pipx install tidyx-cli
```

Verify installation:

```bash
tidyx --version
tidyx --help
```

Upgrade:

```bash
pipx upgrade tidyx-cli
```

Uninstall:

```bash
pipx uninstall tidyx-cli
```

Install from a GitHub release tag:

```bash
pipx install git+https://github.com/MAHMOUDIFARID/tidyx.git@v0.1.0
```

Install from source:

```bash
git clone https://github.com/MAHMOUDIFARID/tidyx.git
cd tidyx
python -m pip install .
```

Editable development install:

```bash
python -m pip install -e ".[dev]"
```

With `pipx` from a local checkout:

```bash
pipx install .
```

Python module execution also works:

```bash
python -m tidyx --help
```

## Quick Demo

Before:

```text
demo/
  report.pdf
  vacation.JPG
  budget.xlsx
  installer.exe
  mystery.bin
```

Preview first:

```bash
tidyx clean ./demo --dry-run
```

Apply the organization:

```bash
tidyx clean ./demo
```

After:

```text
demo/
  Documents/
    report.pdf
  Images/
    vacation.JPG
  Installers/
    installer.exe
  Spreadsheets/
    budget.xlsx
  Unknown/
    mystery.bin
  .tidyx/
    history.json
```

## Commands

Scan a folder:

```bash
tidyx scan ~/Downloads
```

Preview organization:

```bash
tidyx clean ~/Downloads --dry-run
```

Organize files:

```bash
tidyx clean ~/Downloads
```

Preview filename cleanup:

```bash
tidyx rename ~/Downloads --dry-run
```

Rename files:

```bash
tidyx rename ~/Downloads
tidyx rename ~/Downloads --style snake
tidyx rename ~/Downloads --style clean
```

Before and after:

```text
My File (FINAL)!!.PDF -> my-file-final.pdf
Quarterly Report.PDF -> quarterly-report.pdf
My File Name.PDF --style snake -> my_file_name.pdf
My File (FINAL)!!.PDF --style clean -> My File FINAL.pdf
```

Show recent operation history:

```bash
tidyx history --root ~/Downloads
```

Undo an operation:

```bash
tidyx undo <operation_id> --root ~/Downloads
```

Find duplicate files:

```bash
tidyx duplicates ~/Downloads
tidyx duplicates ~/Downloads --json
```

Generate storage reports:

```bash
tidyx report ~/Downloads
tidyx report ~/Downloads --json
```

Use config:

```bash
tidyx clean ~/Downloads --config examples/sample-config.yml --dry-run
tidyx rename ~/Downloads --config examples/sample-config.yml --style snake
```

## JSON Output

Duplicate output:

```json
[
  {
    "group": 1,
    "size": 1024,
    "sha256": "b94d27b9934d3e08...",
    "files": ["/tmp/demo/a.txt", "/tmp/demo/copy.txt"]
  }
]
```

Report output:

```json
{
  "root": "/tmp/demo",
  "total_files": 12,
  "total_size": 43810,
  "folder_count": 4,
  "most_common_category": "Documents",
  "categories": []
}
```

## Configuration

TidyX accepts YAML config through either global or command-level `--config`:

```bash
tidyx --config tidyx.yml scan ~/Downloads
tidyx clean ~/Downloads --config tidyx.yml --dry-run
```

Example:

```yaml
categories:
  Documents:
    - .md
    - .rst
rules:
  ".pdf": "Documents/PDFs"
  ".docx": "Documents/Word"
  ".jpg": "Media/Images"
  ".png": "Media/Images"
  ".mp4": "Media/Videos"
ignore:
  - "*.tmp"
  - "*.bak"
  - "node_modules/*"
rename:
  style: "kebab"
```

Config behavior:

- `categories` extends built-in extension categories.
- `rules` maps extensions to custom destination folders.
- `ignore` prevents matching files from being moved, renamed, scanned, or reported.
- `rename.style` sets the default rename style.
- CLI flags override config values.

## Safety Guarantees

- TidyX never deletes files.
- TidyX never overwrites existing files.
- Conflicts are resolved with suffixes like `file (1).txt`.
- Hidden files are skipped by default.
- Symlinks are not followed by default.
- `scan`, `report`, and `duplicates` are read-only.
- `clean --dry-run` and `rename --dry-run` do not change files or write history.
- Real `clean` and `rename` operations record successful moves only.
- `undo` uses the same no-overwrite conflict strategy and does not delete directories.

## Categories

Default organization folders:

- `Documents`
- `Images`
- `Videos`
- `Audio`
- `Archives`
- `Code`
- `Installers`
- `Spreadsheets`
- `Presentations`
- `Unknown`

## Demo

See [examples/README.md](examples/README.md) for a temporary demo folder workflow, sample config, and before/after tree examples.

## Architecture

- `cli.py`: Typer commands, Rich rendering, and config resolution.
- `scanner.py`: Safe directory traversal and file classification.
- `organizer.py`: Move planning and clean execution.
- `renamer.py`: Smart rename planning and execution.
- `duplicates.py`: Size-grouped SHA-256 duplicate detection.
- `reporter.py`: Storage summaries and JSON-ready report data.
- `history.py`: JSON history, atomic writes, and undo.
- `categories.py`: Built-in categories and Pydantic config models.
- `utils.py`: Shared path validation, ignore matching, formatting, and config loading.

## Development

Install dev dependencies:

```bash
python -m pip install -e ".[dev]"
```

Run checks:

```bash
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

PowerShell helper:

```powershell
.\scripts\dev.ps1 check
```

Make helper:

```bash
make check
```

## Limitations

- TidyX does not inspect file contents for category detection; categories are extension-based.
- TidyX does not delete duplicate files.
- Empty folders left after undo are not removed.
- Hidden-file and symlink handling is intentionally conservative and not yet user-configurable.
- History is stored inside each cleaned root by default at `.tidyx/history.json`.

## Roadmap

- Optional include-hidden and follow-symlink flags.
- Interactive confirmation mode for large clean operations.
- Exportable operation plans.
- More built-in category presets.
- Optional user-level history location.
