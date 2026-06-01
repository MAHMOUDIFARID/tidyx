from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, cast

import typer
from rich.console import Console
from rich.table import Table

from tidyx import __version__
from tidyx.categories import (
    CATEGORY_NAMES,
    DEFAULT_RENAME_STYLE,
    RenameStyle,
    TidyXConfig,
    build_category_map,
)
from tidyx.duplicates import DuplicateGroup, duplicate_groups_to_jsonable, find_duplicates
from tidyx.history import HistoryError, UndoResult, list_operations, undo_operation
from tidyx.organizer import CleanResult, clean_directory
from tidyx.renamer import RenameResult, rename_directory
from tidyx.reporter import StorageReport, build_storage_report, storage_report_to_jsonable
from tidyx.scanner import ScanResult, scan_directory
from tidyx.utils import ConfigError, TidyXError, format_bytes, load_config

app = typer.Typer(
    help="Safely scan and organize folders by file type.",
    no_args_is_help=True,
)
console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"TidyX {__version__}")
        raise typer.Exit()


def _config_callback(value: Path | None) -> Path | None:
    return value


ConfigOption = Annotated[
    Path | None,
    typer.Option(
        "--config",
        "-c",
        callback=_config_callback,
        help="Optional YAML config file with category extension overrides.",
    ),
]


@app.callback()
def main(
    ctx: typer.Context,
    config: ConfigOption = None,
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_version_callback,
            help="Show the TidyX version and exit.",
            is_eager=True,
        ),
    ] = False,
) -> None:
    """TidyX command line interface."""
    _ = version
    try:
        loaded_config = load_config(config)
    except ConfigError as exc:
        _exit_with_error(str(exc))
    ctx.obj = {"config": loaded_config, "category_map": build_category_map(loaded_config)}


@app.command()
def scan(
    ctx: typer.Context,
    path: Annotated[Path, typer.Argument(help="Directory to scan.")],
    config: ConfigOption = None,
) -> None:
    """Show a summary of files by category without changing anything."""
    try:
        loaded_config = _get_command_config(ctx, config)
        result = scan_directory(
            path,
            category_map=build_category_map(loaded_config),
            ignore_patterns=loaded_config.ignore,
        )
    except TidyXError as exc:
        _exit_with_error(str(exc))

    _render_scan_result(result)
    _render_errors(result.errors)


@app.command()
def clean(
    ctx: typer.Context,
    path: Annotated[Path, typer.Argument(help="Directory to organize.")],
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run",
            help="Preview planned moves without changing files.",
        ),
    ] = False,
    config: ConfigOption = None,
) -> None:
    """Organize files into category folders."""
    try:
        loaded_config = _get_command_config(ctx, config)
        result = clean_directory(
            path,
            dry_run=dry_run,
            category_map=build_category_map(loaded_config),
            destination_rules=loaded_config.rules,
            ignore_patterns=loaded_config.ignore,
        )
    except TidyXError as exc:
        _exit_with_error(str(exc))

    _render_clean_result(result)
    _render_errors(result.errors)


@app.command()
def rename(
    ctx: typer.Context,
    path: Annotated[Path, typer.Argument(help="Directory containing files to rename.")],
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Preview planned renames without changing files."),
    ] = False,
    style: Annotated[
        str | None,
        typer.Option("--style", help="Rename style: kebab, snake, or clean."),
    ] = None,
    config: ConfigOption = None,
) -> None:
    """Safely normalize filenames in a directory."""
    try:
        loaded_config = _get_command_config(ctx, config)
        rename_style = _resolve_rename_style(style, loaded_config)
        result = rename_directory(
            path,
            dry_run=dry_run,
            style=rename_style,
            category_map=build_category_map(loaded_config),
            ignore_patterns=loaded_config.ignore,
        )
    except TidyXError as exc:
        _exit_with_error(str(exc))
    except ValueError as exc:
        _exit_with_error(str(exc))

    _render_rename_result(result)
    _render_errors(result.errors)


@app.command()
def report(
    ctx: typer.Context,
    path: Annotated[Path, typer.Argument(help="Directory to summarize.")],
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Print machine-readable JSON output."),
    ] = False,
    config: ConfigOption = None,
) -> None:
    """Show a storage report for a directory."""
    try:
        loaded_config = _get_command_config(ctx, config)
        result = build_storage_report(
            path,
            category_map=build_category_map(loaded_config),
            ignore_patterns=loaded_config.ignore,
        )
    except TidyXError as exc:
        _exit_with_error(str(exc))

    if json_output:
        console.print_json(json.dumps(storage_report_to_jsonable(result)))
        return
    _render_storage_report(result)


@app.command("history")
def history_command(
    root: Annotated[
        Path | None,
        typer.Option(
            "--root",
            help="Root directory whose .tidyx history should be listed.",
        ),
    ] = None,
    limit: Annotated[int, typer.Option("--limit", help="Maximum operations to show.")] = 10,
) -> None:
    """List recent operations for a cleaned root directory."""
    try:
        operations = list_operations(root or Path.cwd(), limit=limit)
    except TidyXError as exc:
        _exit_with_error(str(exc))

    _render_history(operations)


@app.command()
def undo(
    operation_id: Annotated[str, typer.Argument(help="History operation ID to undo.")],
    root: Annotated[
        Path | None,
        typer.Option(
            "--root",
            help="Root directory whose .tidyx history should be used.",
        ),
    ] = None,
) -> None:
    """Move files from a clean operation back to their original paths."""
    try:
        result = undo_operation(operation_id, root or Path.cwd())
    except HistoryError as exc:
        _exit_with_error(str(exc))

    _render_undo_result(result)
    _render_errors(result.errors)
    for missing in result.missing:
        console.print(f"[yellow]Warning:[/yellow] Moved file is missing: {missing}")


@app.command()
def duplicates(
    ctx: typer.Context,
    path: Annotated[Path, typer.Argument(help="Directory to inspect for duplicate files.")],
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Print machine-readable JSON output."),
    ] = False,
    config: ConfigOption = None,
) -> None:
    """Find duplicate files by SHA-256 content hash."""
    try:
        loaded_config = _get_command_config(ctx, config)
        groups = find_duplicates(path, ignore_patterns=loaded_config.ignore)
    except TidyXError as exc:
        _exit_with_error(str(exc))

    if json_output:
        console.print_json(json.dumps(duplicate_groups_to_jsonable(groups)))
        return
    _render_duplicate_groups(groups)


def _render_scan_result(result: ScanResult) -> None:
    table = Table(title=f"Scan summary: {result.root}")
    table.add_column("Category", style="cyan")
    table.add_column("Files", justify="right")
    table.add_column("Size", justify="right")

    counts = result.counts_by_category
    sizes = result.size_by_category
    for category in CATEGORY_NAMES:
        table.add_row(category, str(counts[category]), format_bytes(sizes[category]))

    console.print(table)
    console.print(f"Total files: [bold]{result.total_files}[/bold]")
    console.print(f"Total size: [bold]{format_bytes(result.total_size)}[/bold]")


def _render_clean_result(result: CleanResult) -> None:
    title = "Planned moves" if result.dry_run else "Completed moves"
    table = Table(title=f"{title}: {result.root}")
    table.add_column("Category", style="cyan")
    table.add_column("Source")
    table.add_column("Destination")

    for move in result.moves:
        table.add_row(
            move.category,
            str(move.source.relative_to(result.root)),
            str(move.destination.relative_to(result.root)),
        )

    console.print(table)
    action = "planned" if result.dry_run else "completed"
    console.print(f"Moves {action}: [bold]{len(result.moves)}[/bold]")
    if result.dry_run:
        console.print("Dry run only. No files were changed.")
    elif result.operation_id:
        console.print(f"Operation ID: [bold]{result.operation_id}[/bold]")


def _render_rename_result(result: RenameResult) -> None:
    title = "Planned renames" if result.dry_run else "Completed renames"
    table = Table(title=f"{title}: {result.root}")
    table.add_column("Category", style="cyan")
    table.add_column("Source")
    table.add_column("Destination")

    for move in result.moves:
        table.add_row(
            move.category,
            str(move.source.relative_to(result.root)),
            str(move.destination.relative_to(result.root)),
        )

    console.print(table)
    action = "planned" if result.dry_run else "completed"
    console.print(f"Renames {action}: [bold]{len(result.moves)}[/bold]")
    if result.dry_run:
        console.print("Dry run only. No files were changed.")
    elif result.operation_id:
        console.print(f"Operation ID: [bold]{result.operation_id}[/bold]")


def _render_storage_report(report: StorageReport) -> None:
    summary = Table(title=f"Storage report: {report.root}")
    summary.add_column("Metric")
    summary.add_column("Value")
    summary.add_row("Total files", str(report.total_files))
    summary.add_row("Total size", format_bytes(report.total_size))
    summary.add_row("Folders", str(report.folder_count))
    largest_file = (
        _display_path(report.largest_file.path, report.root) if report.largest_file else ""
    )
    summary.add_row("Largest file", largest_file)
    summary.add_row("Most common category", report.most_common_category or "")
    console.print(summary)

    categories = Table(title="Categories")
    categories.add_column("Category", style="cyan")
    categories.add_column("Files", justify="right")
    categories.add_column("Size", justify="right")
    categories.add_column("Percent", justify="right")
    for category in report.categories:
        categories.add_row(
            category.category,
            str(category.file_count),
            format_bytes(category.total_size),
            f"{category.percentage:.1f}%",
        )
    console.print(categories)

    largest = Table(title="Top 10 largest files")
    largest.add_column("File")
    largest.add_column("Category", style="cyan")
    largest.add_column("Size", justify="right")
    for file in report.largest_files:
        largest.add_row(
            _display_path(file.path, report.root),
            file.category,
            format_bytes(file.size),
        )
    console.print(largest)


def _render_history(operations: list[dict[str, object]]) -> None:
    table = Table(title="TidyX history")
    table.add_column("Operation ID")
    table.add_column("Type")
    table.add_column("Timestamp")
    table.add_column("Moves", justify="right")
    table.add_column("Status")
    table.add_column("Root")

    for operation in operations:
        moves = operation.get("moves", [])
        table.add_row(
            str(operation.get("operation_id", "")),
            str(operation.get("operation_type", operation.get("type", ""))),
            str(operation.get("timestamp", "")),
            str(len(moves) if isinstance(moves, list) else 0),
            "undone" if operation.get("undone") else "",
            str(operation.get("root_path", "")),
        )

    console.print(table)
    console.print(f"Operations shown: [bold]{len(operations)}[/bold]")


def _render_undo_result(result: UndoResult) -> None:
    table = Table(title=f"Undo: {result.operation_id}")
    table.add_column("Category", style="cyan")
    table.add_column("Moved file")
    table.add_column("Restored path")

    for move in result.restored:
        table.add_row(
            move.category,
            _display_path(move.source, result.root),
            _display_path(move.destination, result.root),
        )

    console.print(table)
    console.print(f"Files restored: [bold]{len(result.restored)}[/bold]")
    if result.undo_operation_id:
        console.print(f"Undo operation ID: [bold]{result.undo_operation_id}[/bold]")


def _render_duplicate_groups(groups: list[DuplicateGroup]) -> None:
    table = Table(title="Duplicate files")
    table.add_column("Group", justify="right")
    table.add_column("File")
    table.add_column("Size", justify="right")
    table.add_column("Hash prefix")

    for group in groups:
        for file in group.files:
            table.add_row(
                str(group.number),
                str(file.path),
                format_bytes(file.size),
                file.sha256[:12],
            )

    console.print(table)
    console.print(f"Duplicate groups: [bold]{len(groups)}[/bold]")


def _display_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _get_command_config(ctx: typer.Context, config: Path | None) -> TidyXConfig:
    if config is not None:
        return load_config(config)
    return ctx.obj["config"]


def _resolve_rename_style(style: str | None, config: TidyXConfig) -> RenameStyle:
    selected = style or config.rename.style or DEFAULT_RENAME_STYLE
    if selected not in {"kebab", "snake", "clean"}:
        msg = f"Unsupported rename style: {selected}"
        raise ValueError(msg)
    return cast(RenameStyle, selected)


def _render_errors(errors: list[str]) -> None:
    for error in errors:
        console.print(f"[yellow]Warning:[/yellow] {error}")


def _exit_with_error(message: str) -> None:
    console.print(f"[red]Error:[/red] {message}")
    raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
