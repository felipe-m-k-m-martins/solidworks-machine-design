#!/usr/bin/env python3
"""Extract the preview images stored inside SolidWorks files, without SolidWorks.

SolidWorks 2015+ files keep a PNG thumbnail of the model in the "PreviewPNG"
section, and drawings also keep one PNG per sheet in "Images/Sheet_<n>".
This script reads those sections with the section reader of sw_report.py and
writes them as PNG files, together with an index.md that shows them as a
gallery. The SolidWorks files are only read, never changed.

Only the Python standard library is needed.

Usage:
    python tools/sw_preview.py                    # all project folders -> previews/
    python tools/sw_preview.py oil-pump           # one folder
    python tools/sw_preview.py --out /tmp/prev    # another output folder

Exit status is 1 if a SolidWorks file has no preview image.
"""

from __future__ import annotations

import argparse
import re
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sw_report import DEFAULT_FOLDERS, REPO_ROOT, _part_number, read_sections  # noqa: E402

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
SOLIDWORKS_SUFFIXES = (".sldasm", ".sldprt", ".slddrw")
SHEET_SECTION = re.compile(r"Images/Sheet_(\d+)$")


def png_size(data: bytes) -> tuple[int, int]:
    """Return (width, height) read from the IHDR chunk of a PNG image."""
    if not data.startswith(PNG_SIGNATURE) or data[12:16] != b"IHDR":
        raise ValueError("not a PNG image")
    return struct.unpack(">II", data[16:24])


@dataclass
class Previews:
    source: Path
    model: bytes | None
    sheets: list[bytes] = field(default_factory=list)


def read_previews(path: Path) -> Previews:
    sections = read_sections(path.read_bytes())
    model = sections.get("PreviewPNG")
    if model is not None and not model.startswith(PNG_SIGNATURE):
        model = None
    numbered = []
    for name, content in sections.items():
        match = SHEET_SECTION.match(name)
        if match and content.startswith(PNG_SIGNATURE):
            numbered.append((int(match.group(1)), content))
    return Previews(path, model, [content for _, content in sorted(numbered)])


def _sort_key(path: Path) -> tuple[int, int, str]:
    order = {".sldasm": 0, ".sldprt": 1, ".slddrw": 2}
    return order[path.suffix.lower()], _part_number(path.stem), path.name


def solidworks_files(folder: Path) -> list[Path]:
    files = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SOLIDWORKS_SUFFIXES]
    return sorted(files, key=_sort_key)


def export_folder(folder: Path, out_dir: Path) -> tuple[list[str], list[str], int]:
    """Write the previews of one folder.

    Return the index.md lines, the files without a preview and the number of
    images written.
    """
    target = out_dir / folder.name
    target.mkdir(parents=True, exist_ok=True)
    lines = [f"## {folder.name}", "", "| File | Preview |", "|---|---|"]
    without_preview: list[str] = []
    written = 0
    for path in solidworks_files(folder):
        previews = read_previews(path)
        images: list[tuple[str, bytes]] = []
        if previews.model is not None:
            images.append((f"{path.name}.png", previews.model))
        for number, sheet in enumerate(previews.sheets, start=1):
            images.append((f"{path.name} - sheet {number}.png", sheet))
        if not images:
            without_preview.append(path.name)
            lines.append(f"| {path.name} | no preview stored |")
            continue
        cells = []
        for file_name, data in images:
            (target / file_name).write_bytes(data)
            written += 1
            width, height = png_size(data)
            link = quote(f"{folder.name}/{file_name}")
            cells.append(f'<img src="{link}" width="240" alt="{file_name}"> {width}x{height}')
        lines.append(f"| {path.name} | {' '.join(cells)} |")
    lines.append("")
    return lines, without_preview, written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("folders", nargs="*", help="project folders (default: all)")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "previews", help="output folder (default: previews/)")
    args = parser.parse_args(argv)

    folders = [Path(f) for f in args.folders] or [REPO_ROOT / f for f in DEFAULT_FOLDERS]
    args.out.mkdir(parents=True, exist_ok=True)
    index = ["# Preview images", "", "Images read from the PreviewPNG and Images/Sheet_<n> sections of each file.", ""]
    missing: list[str] = []
    count = 0
    for folder in folders:
        lines, without_preview, written = export_folder(folder, args.out)
        index += lines
        missing += [f"{folder.name}/{name}" for name in without_preview]
        count += written
    (args.out / "index.md").write_text("\n".join(index), encoding="utf-8")
    print(f"{count} images written to {args.out}")
    if missing:
        print("Files without a preview image: " + ", ".join(missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
