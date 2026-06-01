from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from tidyx.scanner import FileInfo, scan_directory


@dataclass(frozen=True)
class MovePlan:
    source: Path
    destination: Path
    category: str
    size: int


@dataclass
class CleanResult:
    root: Path
    moves: list[MovePlan]
    dry_run: bool
    errors: list[str]
    operation_id: str | None = None


def build_move_plans(
    path: Path,
    *,
    category_map: dict[str, frozenset[str]] | None = None,
    destination_rules: dict[str, str] | None = None,
    ignore_patterns: list[str] | None = None,
    include_hidden: bool = False,
    follow_symlinks: bool = False,
) -> CleanResult:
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
        destination_dir = _destination_dir_for_file(scan.root, file, destination_rules)
        if file.path.parent == destination_dir:
            continue
        destination = unique_destination(destination_dir / file.path.name, reserved)
        reserved.add(destination)
        moves.append(_plan_from_file(file, destination))

    return CleanResult(root=scan.root, moves=moves, dry_run=True, errors=scan.errors)


def clean_directory(
    path: Path,
    *,
    dry_run: bool = True,
    category_map: dict[str, frozenset[str]] | None = None,
    destination_rules: dict[str, str] | None = None,
    ignore_patterns: list[str] | None = None,
    include_hidden: bool = False,
    follow_symlinks: bool = False,
) -> CleanResult:
    result = build_move_plans(
        path,
        category_map=category_map,
        destination_rules=destination_rules,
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
            move.destination.parent.mkdir(parents=True, exist_ok=True)
            move.source.rename(move.destination)
        except PermissionError:
            errors.append(f"Permission denied while moving: {move.source}")
        except OSError as exc:
            errors.append(f"Could not move {move.source} to {move.destination}: {exc}")
        else:
            completed_moves.append(move)

    operation_id = None
    try:
        from tidyx.history import HistoryError, record_clean_operation

        operation_id = record_clean_operation(result.root, completed_moves)
    except HistoryError as exc:
        errors.append(f"Could not write history: {exc}")

    return CleanResult(
        root=result.root,
        moves=completed_moves,
        dry_run=False,
        errors=errors,
        operation_id=operation_id,
    )


def unique_destination(candidate: Path, reserved: set[Path] | None = None) -> Path:
    reserved = reserved or set()
    if not candidate.exists() and candidate not in reserved:
        return candidate

    parent = candidate.parent
    stem = candidate.stem
    suffix = candidate.suffix
    counter = 1
    while True:
        destination = parent / f"{stem} ({counter}){suffix}"
        if not destination.exists() and destination not in reserved:
            return destination
        counter += 1


def _plan_from_file(file: FileInfo, destination: Path) -> MovePlan:
    return MovePlan(
        source=file.path,
        destination=destination,
        category=file.category,
        size=file.size,
    )


def _destination_dir_for_file(
    root: Path,
    file: FileInfo,
    destination_rules: dict[str, str] | None,
) -> Path:
    if destination_rules and file.path.suffix.lower() in destination_rules:
        return root / destination_rules[file.path.suffix.lower()]
    return root / file.category
