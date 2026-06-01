# Changelog

All notable changes to TidyX will be documented in this file.

## Unreleased

- Release readiness polish for GitHub issue templates, pull request template, release checklist, and portfolio summary.
- Added a dependency-free terminal demo folder generator.
- Added README badges and a concise Quick Demo.

## v0.1.0

- Safe folder organization by file type with no deletes and no overwrites.
- Dry-run mode for clean and rename operations.
- JSON operation history for successful real operations.
- Undo support for clean and rename operations.
- Duplicate detection using file-size grouping and SHA-256 content hashes.
- Smart rename with `kebab`, `snake`, and `clean` styles.
- Storage reports with Rich terminal tables and JSON output.
- YAML config for custom extension destination rules, ignore patterns, and rename defaults.
- JSON output for duplicate detection and storage reports.
- Packaging metadata, editable install support, `tidyx --version`, and `python -m tidyx`.
- GitHub Actions CI for ruff, ruff format, and pytest across supported Python versions.
