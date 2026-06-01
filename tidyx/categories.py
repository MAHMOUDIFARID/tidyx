from __future__ import annotations

from types import MappingProxyType
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

CATEGORY_NAMES = (
    "Documents",
    "Images",
    "Videos",
    "Audio",
    "Archives",
    "Code",
    "Installers",
    "Spreadsheets",
    "Presentations",
    "Unknown",
)

RenameStyle = Literal["kebab", "snake", "clean"]
DEFAULT_RENAME_STYLE: RenameStyle = "kebab"

DEFAULT_CATEGORIES: MappingProxyType[str, frozenset[str]] = MappingProxyType(
    {
        "Documents": frozenset(
            {
                ".doc",
                ".docx",
                ".epub",
                ".md",
                ".odt",
                ".pdf",
                ".rtf",
                ".txt",
            }
        ),
        "Images": frozenset(
            {
                ".bmp",
                ".gif",
                ".heic",
                ".jpeg",
                ".jpg",
                ".png",
                ".raw",
                ".svg",
                ".tif",
                ".tiff",
                ".webp",
            }
        ),
        "Videos": frozenset(
            {
                ".avi",
                ".flv",
                ".m4v",
                ".mkv",
                ".mov",
                ".mp4",
                ".mpeg",
                ".mpg",
                ".webm",
                ".wmv",
            }
        ),
        "Audio": frozenset(
            {
                ".aac",
                ".aiff",
                ".flac",
                ".m4a",
                ".mp3",
                ".ogg",
                ".wav",
                ".wma",
            }
        ),
        "Archives": frozenset(
            {
                ".7z",
                ".bz2",
                ".gz",
                ".rar",
                ".tar",
                ".tgz",
                ".xz",
                ".zip",
            }
        ),
        "Code": frozenset(
            {
                ".c",
                ".cpp",
                ".css",
                ".go",
                ".html",
                ".java",
                ".js",
                ".json",
                ".jsx",
                ".py",
                ".rs",
                ".sh",
                ".ts",
                ".tsx",
                ".xml",
                ".yaml",
                ".yml",
            }
        ),
        "Installers": frozenset(
            {
                ".apk",
                ".appimage",
                ".deb",
                ".dmg",
                ".exe",
                ".msi",
                ".pkg",
                ".rpm",
            }
        ),
        "Spreadsheets": frozenset(
            {
                ".csv",
                ".ods",
                ".tsv",
                ".xls",
                ".xlsm",
                ".xlsx",
            }
        ),
        "Presentations": frozenset(
            {
                ".key",
                ".odp",
                ".ppt",
                ".pptx",
            }
        ),
        "Unknown": frozenset(),
    }
)


class RenameConfig(BaseModel):
    style: RenameStyle = DEFAULT_RENAME_STYLE


class TidyXConfig(BaseModel):
    """Optional configuration loaded from YAML."""

    categories: dict[str, list[str]] = Field(default_factory=dict)
    rules: dict[str, str] = Field(default_factory=dict)
    ignore: list[str] = Field(default_factory=list)
    rename: RenameConfig = Field(default_factory=RenameConfig)

    @field_validator("categories")
    @classmethod
    def validate_categories(cls, value: dict[str, list[str]]) -> dict[str, list[str]]:
        invalid = sorted(set(value) - set(CATEGORY_NAMES))
        if invalid:
            joined = ", ".join(invalid)
            msg = f"Unknown category name(s): {joined}"
            raise ValueError(msg)

        normalized: dict[str, list[str]] = {}
        for category, extensions in value.items():
            normalized[category] = [normalize_extension(ext) for ext in extensions]
        return normalized

    @field_validator("rules")
    @classmethod
    def validate_rules(cls, value: dict[str, str]) -> dict[str, str]:
        normalized: dict[str, str] = {}
        for extension, destination in value.items():
            normalized[normalize_extension(extension)] = normalize_destination(destination)
        return normalized

    @field_validator("ignore")
    @classmethod
    def validate_ignore(cls, value: list[str]) -> list[str]:
        patterns = [pattern.strip() for pattern in value]
        if any(not pattern for pattern in patterns):
            msg = "Ignore patterns cannot be empty"
            raise ValueError(msg)
        return patterns

    @model_validator(mode="after")
    def validate_rule_destinations(self) -> TidyXConfig:
        return self


def normalize_extension(extension: str) -> str:
    ext = extension.strip().lower()
    if not ext:
        msg = "Extensions cannot be empty"
        raise ValueError(msg)
    return ext if ext.startswith(".") else f".{ext}"


def normalize_destination(destination: str) -> str:
    cleaned = destination.strip().replace("\\", "/")
    if not cleaned:
        msg = "Rule destinations cannot be empty"
        raise ValueError(msg)
    parts = [part for part in cleaned.split("/") if part]
    if any(part == ".." for part in parts) or cleaned.startswith("/"):
        msg = f"Rule destination must be a safe relative path: {destination}"
        raise ValueError(msg)
    return "/".join(parts)


def build_category_map(config: TidyXConfig | None = None) -> dict[str, frozenset[str]]:
    category_map = {
        category: set(extensions) for category, extensions in DEFAULT_CATEGORIES.items()
    }
    if config:
        for category, extensions in config.categories.items():
            category_map[category].update(extensions)
    return {category: frozenset(extensions) for category, extensions in category_map.items()}


def classify_path(path, category_map: dict[str, frozenset[str]] | None = None) -> str:
    categories = category_map or build_category_map()
    suffix = path.suffix.lower()
    for category in CATEGORY_NAMES:
        if category == "Unknown":
            continue
        if suffix in categories[category]:
            return category
    return "Unknown"
