# TidyX Examples

Use these examples in a temporary folder only. The commands below avoid personal files and start with dry runs.

## Create a Demo Folder

PowerShell:

```powershell
$demo = Join-Path $env:TEMP "tidyx-demo"
Remove-Item $demo -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path $demo | Out-Null
New-Item -ItemType Directory -Path (Join-Path $demo "node_modules") | Out-Null
"pdf" | Set-Content (Join-Path $demo "My File (FINAL)!!.PDF")
"jpg" | Set-Content (Join-Path $demo "family photo.JPG")
"sheet" | Set-Content (Join-Path $demo "budget.xlsx")
"video" | Set-Content (Join-Path $demo "clip.mp4")
"zip" | Set-Content (Join-Path $demo "archive.zip")
"tmp" | Set-Content (Join-Path $demo "notes.tmp")
"package" | Set-Content (Join-Path $demo "node_modules\package.txt")
```

macOS or Linux:

```bash
demo="$(mktemp -d)"
mkdir -p "$demo/node_modules"
printf "pdf" > "$demo/My File (FINAL)!!.PDF"
printf "jpg" > "$demo/family photo.JPG"
printf "sheet" > "$demo/budget.xlsx"
printf "video" > "$demo/clip.mp4"
printf "zip" > "$demo/archive.zip"
printf "tmp" > "$demo/notes.tmp"
printf "package" > "$demo/node_modules/package.txt"
```

## Try TidyX Safely

```bash
tidyx scan "$demo"
tidyx rename "$demo" --config examples/sample-config.yml --dry-run
tidyx clean "$demo" --config examples/sample-config.yml --dry-run
tidyx report "$demo"
tidyx duplicates "$demo"
```

When the dry-run output looks right:

```bash
tidyx rename "$demo" --config examples/sample-config.yml
tidyx clean "$demo" --config examples/sample-config.yml
tidyx history --root "$demo"
```

Use the operation ID from history to undo:

```bash
tidyx undo <operation_id> --root "$demo"
```
