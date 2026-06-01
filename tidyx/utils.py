from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from tidyx.categories import TidyXConfig


class TidyXError(Exception):
    """Base exception for expected TidyX errors."""


class InvalidPathError(TidyXError):
    """Raised when a target path is not usable."""


class ConfigError(TidyXError):
    """Raised when a configuration file cannot be loaded."""


def validate_directory(path: Path) -> Path:
    target = path.expanduser()
    try:
        resolved = target.resolve(strict=True)
    except FileNotFoundError as exc:
        msg = f"Path does not exist: {target}"
        raise InvalidPathError(msg) from exc
    except PermissionError as exc:
        msg = f"Permission denied while accessing: {target}"
        raise InvalidPathError(msg) from exc

    if not resolved.is_dir():
        msg = f"Path is not a directory: {resolved}"
        raise InvalidPathError(msg)
    return resolved


def is_hidden(path: Path, root: Path) -> bool:
    try:
        relative = path.relative_to(root)
    except ValueError:
        relative = path
    return any(part.startswith(".") for part in relative.parts)


def is_ignored(path: Path, root: Path, patterns: list[str] | None = None) -> bool:
    if not patterns:
        return False
    try:
        relative = path.relative_to(root).as_posix()
    except ValueError:
        relative = path.as_posix()
    return any(fnmatch(relative, pattern) or fnmatch(path.name, pattern) for pattern in patterns)


def format_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TiB"


def load_config(path: Path | None) -> TidyXConfig:
    if path is None:
        return TidyXConfig()

    config_path = path.expanduser()
    try:
        with config_path.open("r", encoding="utf-8") as file:
            data: Any = yaml.safe_load(file) or {}
    except OSError as exc:
        msg = f"Could not read config file: {config_path}"
        raise ConfigError(msg) from exc

    if not isinstance(data, dict):
        msg = "Config file must contain a YAML mapping"
        raise ConfigError(msg)

    try:
        return TidyXConfig.model_validate(data)
    except ValidationError as exc:
        msg = f"Invalid config file: {exc}"
        raise ConfigError(msg) from exc
