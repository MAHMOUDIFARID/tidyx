# Security Policy

TidyX is a local file-management tool. It does not upload files, delete files, or intentionally overwrite files.

## Safe Usage

- Run `tidyx clean <path> --dry-run` before organizing real folders.
- Run `tidyx rename <path> --dry-run` before renaming real files.
- Start with a temporary demo folder when trying new config rules.
- Review `.tidyx/history.json` if you need to inspect what a real operation changed.

## Reporting Issues

If you find a safety issue, such as a case where TidyX overwrites files, follows symlinks by default, or handles paths incorrectly, open a private security advisory if the repository supports it. Otherwise, open an issue with a minimal reproduction using temporary files.

Please do not include sensitive file names, directory paths, or personal data in public reports.
