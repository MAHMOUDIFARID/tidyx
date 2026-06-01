from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from tidyx.utils import is_hidden, is_ignored, validate_directory


@dataclass(frozen=True)
class DuplicateFile:
    path: Path
    size: int
    sha256: str


@dataclass(frozen=True)
class DuplicateGroup:
    number: int
    files: list[DuplicateFile]

    @property
    def size(self) -> int:
        return self.files[0].size

    @property
    def sha256(self) -> str:
        return self.files[0].sha256


def find_duplicates(
    path: Path,
    *,
    include_hidden: bool = False,
    follow_symlinks: bool = False,
    ignore_patterns: list[str] | None = None,
) -> list[DuplicateGroup]:
    root = validate_directory(path)
    files_by_size: dict[int, list[Path]] = defaultdict(list)

    for item in root.rglob("*"):
        if not include_hidden and is_hidden(item, root):
            continue
        if is_ignored(item, root, ignore_patterns):
            continue
        if item.is_symlink() and not follow_symlinks:
            continue

        try:
            if item.is_file():
                files_by_size[item.stat().st_size].append(item)
        except OSError:
            continue

    groups: list[DuplicateGroup] = []
    group_number = 1
    for size, same_size_files in files_by_size.items():
        if len(same_size_files) < 2:
            continue

        files_by_hash: dict[str, list[Path]] = defaultdict(list)
        for file_path in same_size_files:
            try:
                files_by_hash[_sha256_file(file_path)].append(file_path)
            except OSError:
                continue

        for digest, duplicate_paths in files_by_hash.items():
            if len(duplicate_paths) < 2:
                continue
            groups.append(
                DuplicateGroup(
                    number=group_number,
                    files=[
                        DuplicateFile(path=file_path, size=size, sha256=digest)
                        for file_path in sorted(duplicate_paths)
                    ],
                )
            )
            group_number += 1

    return groups


def duplicate_groups_to_jsonable(groups: list[DuplicateGroup]) -> list[dict[str, object]]:
    return [
        {
            "group": group.number,
            "size": group.size,
            "sha256": group.sha256,
            "files": [str(file.path) for file in group.files],
        }
        for group in groups
    ]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
