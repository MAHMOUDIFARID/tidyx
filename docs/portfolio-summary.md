# TidyX Portfolio Summary

TidyX is a Python CLI for safely cleaning, organizing, renaming, analyzing, and deduplicating messy folders. It solves a common desktop problem: people want cleaner directories, but file automation can be risky when tools delete, overwrite, or move files without a clear recovery path.

The project is prepared for PyPI as the `tidyx-cli` distribution while exposing a concise `tidyx` command for users.

## Technical Highlights

- Built with Typer for a clean command-line interface and Rich for readable terminal output.
- Uses pathlib throughout for cross-platform path handling.
- Validates YAML configuration with Pydantic.
- Organizes files through extension-based categories and optional custom routing rules.
- Detects duplicate files efficiently by grouping by file size before SHA-256 hashing.
- Provides JSON output for reports and duplicate detection.

## Safety Engineering

TidyX is intentionally conservative. It never deletes files, never overwrites existing files, skips hidden files and symlinks by default, supports dry-run previews, and records successful operations in JSON history so clean and rename actions can be undone.

## Testing and CI

The project includes pytest coverage for scanning, cleaning, history, undo, duplicate detection, rename behavior, reports, config rules, packaging, and CLI entry points. Ruff linting and formatting are enforced locally and in GitHub Actions across supported Python versions.

## Skills Demonstrated

- Python packaging with `pyproject.toml`
- CLI architecture and user-facing command design
- Defensive filesystem programming
- Test-driven feature expansion
- Structured config validation
- CI and release-readiness documentation

## Future Improvements

- Optional flags for hidden files and symlink handling
- Interactive confirmation for large operations
- User-level history storage
- Exportable operation plans
- More built-in category presets
