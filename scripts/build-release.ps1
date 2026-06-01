$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $RepoRoot

$Python = if (Test-Path ".\.venv\Scripts\python.exe") {
    ".\.venv\Scripts\python.exe"
} else {
    "python"
}

function Remove-WithinRepo {
    param([Parameter(Mandatory = $true)][string] $Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }

    $Resolved = (Resolve-Path -LiteralPath $Path).Path
    if (-not $Resolved.StartsWith($RepoRoot.Path)) {
        throw "Refusing to remove outside repository: $Resolved"
    }

    Remove-Item -LiteralPath $Resolved -Recurse -Force
}

Write-Host "Cleaning build artifacts..."
Remove-WithinRepo "dist"
Remove-WithinRepo "build"
Get-ChildItem -Path . -Directory -Filter "*.egg-info" | ForEach-Object {
    Remove-WithinRepo $_.FullName
}

Write-Host "Installing build tools..."
& $Python -m pip install --upgrade build twine

Write-Host "Running tests..."
& $Python -m pytest

Write-Host "Running ruff check..."
& $Python -m ruff check .

Write-Host "Running ruff format check..."
& $Python -m ruff format --check .

Write-Host "Building release artifacts..."
& $Python -m build

Write-Host "Checking release artifacts..."
& $Python -m twine check dist/*

Write-Host ""
Write-Host "Build artifacts are ready in dist/."
Write-Host "Manual upload command, when you are ready:"
Write-Host "  python -m twine upload dist/*"
