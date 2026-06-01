param(
    [ValidateSet("test", "lint", "format", "check")]
    [string] $Task = "check"
)

$ErrorActionPreference = "Stop"
$Python = if (Test-Path ".\.venv\Scripts\python.exe") {
    ".\.venv\Scripts\python.exe"
} else {
    "python"
}

switch ($Task) {
    "test" {
        & $Python -m pytest
    }
    "lint" {
        & $Python -m ruff check .
    }
    "format" {
        & $Python -m ruff format .
    }
    "check" {
        & $Python -m ruff check .
        & $Python -m ruff format --check .
        & $Python -m pytest
    }
}
