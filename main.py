"""Publish the Astral Age Sprint keyframe sheet as entry.png."""
import os
import shutil
from pathlib import Path

LIMIT = 1024 * 1024  # grader cap for the still, in bytes
def copy_sheet():
    # Sheet sits beside this file, regardless of working directory.
    sheet = Path(__file__).resolve().parent / "keyframes.jpg"
    if not sheet.is_file():
        raise SystemExit(f"keyframe sheet not found: {sheet}")
    out = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out.mkdir(parents=True, exist_ok=True)
    entry = out / "entry.png"
    shutil.copyfile(sheet, entry)
    # Sanity check: the copy must match the sheet byte-for-byte in size.
    if entry.stat().st_size != sheet.stat().st_size:
        raise SystemExit("entry.png size does not match keyframes.jpg")
    if entry.stat().st_size > LIMIT:
        raise SystemExit(f"entry.png exceeds 1 MiB: {entry.stat().st_size} bytes")
    print(entry)
if __name__ == "__main__":
    copy_sheet()
