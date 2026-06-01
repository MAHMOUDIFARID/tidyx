# Contributing

Thanks for helping improve TidyX. This project is intentionally conservative: changes should keep file operations safe, predictable, and easy to undo.

## Setup

```bash
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

On macOS or Linux:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Common Commands

PowerShell:

```powershell
.\scripts\dev.ps1 test
.\scripts\dev.ps1 lint
.\scripts\dev.ps1 format
.\scripts\dev.ps1 check
```

Make:

```bash
make test
make lint
make format
make check
```

Direct commands:

```bash
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

## Safety Notes

- Test file operations in temporary folders, not real personal folders.
- Use `--dry-run` before real `clean` or `rename` commands.
- Never add behavior that deletes files.
- Never overwrite existing files; use the shared conflict suffix strategy.
- Keep hidden files and symlinks skipped by default unless an explicit future flag changes that.
- Undo behavior should preserve user data even when files are missing or conflicts exist.
