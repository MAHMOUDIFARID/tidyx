from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tidyx.organizer import unique_destination
from tidyx.utils import TidyXError, validate_directory

if TYPE_CHECKING:
    from tidyx.organizer import MovePlan

HISTORY_DIR_NAME = ".tidyx"
HISTORY_FILE_NAME = "history.json"


class HistoryError(TidyXError):
    """Raised when history cannot be read or an operation cannot be undone."""


@dataclass(frozen=True)
class RestoredMove:
    source: Path
    destination: Path
    original_path: Path
    size: int
    category: str


@dataclass
class UndoResult:
    operation_id: str
    undo_operation_id: str | None
    root: Path
    restored: list[RestoredMove]
    missing: list[Path]
    errors: list[str]


def history_path_for_root(root: Path) -> Path:
    return root / HISTORY_DIR_NAME / HISTORY_FILE_NAME


def load_history(root: Path) -> dict[str, Any]:
    resolved_root = validate_directory(root)
    history_path = history_path_for_root(resolved_root)
    if not history_path.exists():
        return {"operations": []}

    try:
        with history_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        msg = f"History file is invalid JSON: {history_path}"
        raise HistoryError(msg) from exc
    except OSError as exc:
        msg = f"Could not read history file: {history_path}"
        raise HistoryError(msg) from exc

    if not isinstance(data, dict) or not isinstance(data.get("operations"), list):
        msg = f"History file has an invalid structure: {history_path}"
        raise HistoryError(msg)
    return data


def list_operations(root: Path, *, limit: int = 10) -> list[dict[str, Any]]:
    operations = load_history(root)["operations"]
    return list(reversed(operations[-limit:]))


def record_clean_operation(root: Path, moves: list[MovePlan]) -> str | None:
    return _record_file_operation("clean", root, moves)


def record_rename_operation(root: Path, moves: list[MovePlan]) -> str | None:
    return _record_file_operation("rename", root, moves)


def _record_file_operation(operation_type: str, root: Path, moves: list[Any]) -> str | None:
    if not moves:
        return None

    resolved_root = validate_directory(root)
    record = _new_operation_record(
        operation_type=operation_type,
        root=resolved_root,
        moves=[
            {
                "original_path": str(move.source),
                "destination_path": str(move.destination),
                "file_size": move.size,
                "category": move.category,
            }
            for move in moves
        ],
    )
    _append_operation(resolved_root, record)
    return str(record["operation_id"])


def undo_operation(operation_id: str, root: Path) -> UndoResult:
    resolved_root = validate_directory(root)
    history = load_history(resolved_root)
    operations = history["operations"]
    operation = _find_operation(operations, operation_id)

    operation_type = operation.get("operation_type")
    if operation_type not in {"clean", "rename"}:
        msg = f"Only clean and rename operations can be undone: {operation_id}"
        raise HistoryError(msg)
    if operation.get("undone"):
        msg = f"Operation has already been undone: {operation_id}"
        raise HistoryError(msg)

    restored: list[RestoredMove] = []
    missing: list[Path] = []
    errors: list[str] = []
    reserved: set[Path] = set()

    for move in reversed(operation.get("moves", [])):
        source = Path(str(move["destination_path"]))
        original = Path(str(move["original_path"]))
        destination = unique_destination(original, reserved)
        reserved.add(destination)

        if not source.exists():
            missing.append(source)
            continue

        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            source.rename(destination)
        except PermissionError:
            errors.append(f"Permission denied while restoring: {source}")
        except OSError as exc:
            errors.append(f"Could not restore {source} to {destination}: {exc}")
        else:
            restored.append(
                RestoredMove(
                    source=source,
                    destination=destination,
                    original_path=original,
                    size=int(move["file_size"]),
                    category=str(move["category"]),
                )
            )

    undo_record = _new_operation_record(
        operation_type="undo",
        root=resolved_root,
        moves=[
            {
                "original_path": str(move.source),
                "destination_path": str(move.destination),
                "file_size": move.size,
                "category": move.category,
            }
            for move in restored
        ],
        undone_operation_id=operation_id,
    )
    operation["undone"] = True
    operation["undone_by"] = undo_record["operation_id"]
    operations.append(undo_record)
    _write_history_atomic(history_path_for_root(resolved_root), history)

    return UndoResult(
        operation_id=operation_id,
        undo_operation_id=str(undo_record["operation_id"]),
        root=resolved_root,
        restored=restored,
        missing=missing,
        errors=errors,
    )


def _append_operation(root: Path, record: dict[str, Any]) -> None:
    history = load_history(root)
    history["operations"].append(record)
    _write_history_atomic(history_path_for_root(root), history)


def _new_operation_record(
    *,
    operation_type: str,
    root: Path,
    moves: list[dict[str, Any]],
    undone_operation_id: str | None = None,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "operation_id": uuid.uuid4().hex,
        "type": operation_type,
        "operation_type": operation_type,
        "timestamp": datetime.now(UTC).isoformat(),
        "root_path": str(root),
        "moves": moves,
    }
    if undone_operation_id is not None:
        record["undone_operation_id"] = undone_operation_id
    return record


def _find_operation(operations: list[dict[str, Any]], operation_id: str) -> dict[str, Any]:
    for operation in operations:
        if operation.get("operation_id") == operation_id:
            return operation
    msg = f"Operation not found: {operation_id}"
    raise HistoryError(msg)


def _write_history_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, sort_keys=True)
            file.write("\n")
        temporary_path.replace(path)
    except OSError as exc:
        msg = f"Could not write history file: {path}"
        raise HistoryError(msg) from exc
    finally:
        if temporary_path.exists():
            temporary_path.unlink()
