from __future__ import annotations

import tempfile
from pathlib import Path


def main() -> None:
    demo = Path(tempfile.mkdtemp(prefix="tidyx-demo-"))
    files = {
        "Report Draft.PDF": "document placeholder\n",
        "meeting notes.docx": "word document placeholder\n",
        "family photo.JPG": "image placeholder\n",
        "logo final.PNG": "image placeholder\n",
        "Vacation Clip.MP4": "video placeholder\n",
        "archive backup.ZIP": "archive placeholder\n",
        "script example.PY": "print('hello from demo')\n",
        "My File (FINAL)!!.PDF": "messy filename placeholder\n",
        "duplicate-a.txt": "same duplicate content\n",
        "duplicate-b.txt": "same duplicate content\n",
        "ignore.tmp": "temporary file placeholder\n",
    }

    for name, content in files.items():
        (demo / name).write_text(content, encoding="utf-8")

    nested = demo / "node_modules"
    nested.mkdir()
    (nested / "package.txt").write_text("ignored dependency placeholder\n", encoding="utf-8")

    print(f"Created demo folder: {demo}")
    print()
    print("Try these safe commands:")
    print(f"  tidyx scan {demo}")
    print(f"  tidyx duplicates {demo}")
    print(f"  tidyx rename {demo} --dry-run")
    print(f"  tidyx clean {demo} --dry-run")
    print(f"  tidyx report {demo}")
    print()
    print("When the dry-run output looks right:")
    print(f"  tidyx rename {demo}")
    print(f"  tidyx clean {demo}")
    print(f"  tidyx history --root {demo}")


if __name__ == "__main__":
    main()
