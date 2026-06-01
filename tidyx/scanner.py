from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from tidyx.categories import CATEGORY_NAMES, build_category_map, classify_path
from tidyx.utils import is_hidden, is_ignored, validate_directory


@dataclass(frozen=True)
class FileInfo:
    path: Path
    category: str
    size: int


@dataclass
class ScanResult:
    root: Path
    files: list[FileInfo] = field(default_factory=list)
    skipped: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def total_files(self) -> int:
        return len(self.files)

    @property
    def total_size(self) -> int:
        return sum(file.size for file in self.files)

    @property
    def counts_by_category(self) -> Counter[str]:
        counts = Counter(file.category for file in self.files)
        for category in CATEGORY_NAMES:
            counts.setdefault(category, 0)
        return counts

    @property
    def size_by_category(self) -> Counter[str]:
        sizes: Counter[str] = Counter()
        for file in self.files:
            sizes[file.category] += file.size
        for category in CATEGORY_NAMES:
            sizes.setdefault(category, 0)
        return sizes


def scan_directory(
    path: Path,
    *,
    category_map: dict[str, frozenset[str]] | None = None,
    include_hidden: bool = False,
    follow_symlinks: bool = False,
    ignore_patterns: list[str] | None = None,
) -> ScanResult:
    root = validate_directory(path)
    categories = category_map or build_category_map()
    result = ScanResult(root=root)

    for item in root.rglob("*"):
        if not include_hidden and is_hidden(item, root):
            result.skipped.append(item)
            continue
        if is_ignored(item, root, ignore_patterns):
            result.skipped.append(item)
            continue
        if item.is_symlink() and not follow_symlinks:
            result.skipped.append(item)
            continue

        try:
            if not item.is_file():
                continue
            stat = item.stat()
        except PermissionError:
            result.errors.append(f"Permission denied: {item}")
            continue
        except OSError as exc:
            result.errors.append(f"Could not inspect {item}: {exc}")
            continue

        result.files.append(
            FileInfo(
                path=item,
                category=classify_path(item, categories),
                size=stat.st_size,
            )
        )

    return result
