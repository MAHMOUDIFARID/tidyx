from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from tidyx.categories import CATEGORY_NAMES
from tidyx.scanner import FileInfo, scan_directory
from tidyx.utils import is_hidden, is_ignored, validate_directory


@dataclass(frozen=True)
class CategoryReport:
    category: str
    file_count: int
    total_size: int
    percentage: float


@dataclass(frozen=True)
class StorageReport:
    root: Path
    total_files: int
    total_size: int
    folder_count: int
    largest_file: FileInfo | None
    most_common_category: str | None
    categories: list[CategoryReport]
    largest_files: list[FileInfo]


def build_storage_report(
    path: Path,
    *,
    category_map: dict[str, frozenset[str]] | None = None,
    ignore_patterns: list[str] | None = None,
    include_hidden: bool = False,
    follow_symlinks: bool = False,
) -> StorageReport:
    root = validate_directory(path)
    scan = scan_directory(
        root,
        category_map=category_map,
        include_hidden=include_hidden,
        follow_symlinks=follow_symlinks,
        ignore_patterns=ignore_patterns,
    )
    folder_count = _count_folders(
        root,
        include_hidden=include_hidden,
        follow_symlinks=follow_symlinks,
        ignore_patterns=ignore_patterns,
    )
    largest_files = sorted(scan.files, key=lambda file: file.size, reverse=True)[:10]
    largest_file = largest_files[0] if largest_files else None
    counts = scan.counts_by_category
    most_common_category = _most_common_category(counts)

    categories: list[CategoryReport] = []
    sizes = scan.size_by_category
    for category in CATEGORY_NAMES:
        total_size = sizes[category]
        percentage = (total_size / scan.total_size * 100) if scan.total_size else 0
        categories.append(
            CategoryReport(
                category=category,
                file_count=counts[category],
                total_size=total_size,
                percentage=percentage,
            )
        )

    return StorageReport(
        root=scan.root,
        total_files=scan.total_files,
        total_size=scan.total_size,
        folder_count=folder_count,
        largest_file=largest_file,
        most_common_category=most_common_category,
        categories=categories,
        largest_files=largest_files,
    )


def storage_report_to_jsonable(report: StorageReport) -> dict[str, object]:
    return {
        "root": str(report.root),
        "total_files": report.total_files,
        "total_size": report.total_size,
        "folder_count": report.folder_count,
        "largest_file": _file_to_jsonable(report.largest_file),
        "most_common_category": report.most_common_category,
        "categories": [
            {
                "category": category.category,
                "file_count": category.file_count,
                "total_size": category.total_size,
                "percentage": category.percentage,
            }
            for category in report.categories
        ],
        "largest_files": [_file_to_jsonable(file) for file in report.largest_files],
    }


def _count_folders(
    root: Path,
    *,
    include_hidden: bool,
    follow_symlinks: bool,
    ignore_patterns: list[str] | None,
) -> int:
    count = 0
    for item in root.rglob("*"):
        if not include_hidden and is_hidden(item, root):
            continue
        if is_ignored(item, root, ignore_patterns):
            continue
        if item.is_symlink() and not follow_symlinks:
            continue
        if item.is_dir():
            count += 1
    return count


def _most_common_category(counts: Counter[str]) -> str | None:
    positive_counts = [(category, count) for category, count in counts.items() if count > 0]
    if not positive_counts:
        return None
    return max(positive_counts, key=lambda item: item[1])[0]


def _file_to_jsonable(file: FileInfo | None) -> dict[str, object] | None:
    if file is None:
        return None
    return {
        "path": str(file.path),
        "category": file.category,
        "size": file.size,
    }
