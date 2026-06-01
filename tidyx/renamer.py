from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from tidyx.categories import DEFAULT_RENAME_STYLE, RenameStyle
from tidyx.organizer import MovePlan, unique_destination
from tidyx.scanner import scan_directory


@dataclass
class RenameResult:
    root: Path
    moves: list[MovePlan]
    dry_run: bool
    errors: list[str]
    operation_id: str | None = None


def build_rename_plans(
    path: Path,
    *,
    style: RenameStyle = DEFAULT_RENAME_STYLE,
    category_map: dict[str, frozenset[str]] | None = None,
    ignore_patterns: list[str] | None = None,
    include_hidden: bool = False,
    follow_symlinks: bool = False,
) -> RenameResult:
    scan = scan_directory(
        path,
        category_map=category_map,
        include_hidden=include_hidden,
        follow_symlinks=follow_symlinks,
        ignore_patterns=ignore_patterns,
    )
    reserved: set[Path] = set()
    moves: list[MovePlan] = []

    for file in scan.files:
        renamed = rename_filename(file.path.name, style)
        if renamed == file.path.name:
            continue
        destination = unique_destination(file.path.with_name(renamed), reserved)
        reserved.add(destination)
        moves.append(
            MovePlan(
                source=file.path,
                destination=destination,
                category=file.category,
                size=file.size,
            )
        )

    return RenameResult(root=scan.root, moves=moves, dry_run=True, errors=scan.errors)


def rename_directory(
    path: Path,
    *,
    dry_run: bool = True,
    style: RenameStyle = DEFAULT_RENAME_STYLE,
    category_map: dict[str, frozenset[str]] | None = None,
    ignore_patterns: list[str] | None = None,
    include_hidden: bool = False,
    follow_symlinks: bool = False,
) -> RenameResult:
    result = build_rename_plans(
        path,
        style=style,
        category_map=category_map,
        ignore_patterns=ignore_patterns,
        include_hidden=include_hidden,
        follow_symlinks=follow_symlinks,
    )
    result.dry_run = dry_run

    if dry_run:
        return result

    errors = list(result.errors)
    completed_moves: list[MovePlan] = []
    for move in result.moves:
        try:
            move.source.rename(move.destination)
        except PermissionError:
            errors.append(f"Permission denied while renaming: {move.source}")
        except OSError as exc:
            errors.append(f"Could not rename {move.source} to {move.destination}: {exc}")
        else:
            completed_moves.append(move)

    operation_id = None
    try:
        from tidyx.history import HistoryError, record_rename_operation

        operation_id = record_rename_operation(result.root, completed_moves)
    except HistoryError as exc:
        errors.append(f"Could not write history: {exc}")

    return RenameResult(
        root=result.root,
        moves=completed_moves,
        dry_run=False,
        errors=errors,
        operation_id=operation_id,
    )


def rename_filename(filename: str, style: RenameStyle) -> str:
    path = Path(filename)
    extension = path.suffix.lower()
    stem = path.stem

    if style == "kebab":
        new_stem = _separator_style(stem, "-")
    elif style == "snake":
        new_stem = _separator_style(stem, "_")
    elif style == "clean":
        new_stem = _clean_style(stem)
    else:
        msg = f"Unsupported rename style: {style}"
        raise ValueError(msg)

    return f"{new_stem or 'file'}{extension}"


def _separator_style(stem: str, separator: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9]+", separator, stem.lower())
    normalized = re.sub(f"{re.escape(separator)}+", separator, normalized)
    return normalized.strip(separator)


def _clean_style(stem: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9]+", " ", stem)
    words = normalized.split()
    return " ".join(word[:1].upper() + word[1:] for word in words)
