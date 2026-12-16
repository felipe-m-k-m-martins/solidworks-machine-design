#!/usr/bin/env python3
"""List the sheets and views of SolidWorks drawings, without SolidWorks.

SolidWorks 2015+ drawings keep a property list in the
"docProps/ISolidWorksInformation.xml" section. This script reads it with the
section reader of sw_report.py and prints, for each drawing:
  * every sheet with its paper size and scale ("SW-All Sheet Names" and
    "SW-All Sheet Format Data");
  * every view with the sheet it is on and the model file it shows
    ("SW-Config-Model-View-Sheet-List");
  * whether that model file is in the same folder as the drawing, and if not,
    the file of the folder that has the same part number.

Only file names are printed, never the full paths stored in the drawing.
The SolidWorks files are only read, never changed. Only the Python standard
library is needed.

Usage:
    python tools/sw_drawings.py                  # all project folders
    python tools/sw_drawings.py vane-compressor  # one folder
    python tools/sw_drawings.py --markdown       # Markdown tables
    python tools/sw_drawings.py --strict         # exit 1 if a model is not in the folder
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sw_report import (  # noqa: E402
    DEFAULT_FOLDERS,
    REPO_ROOT,
    _decode_xml,
    _local,
    _norm,
    _part_number,
    read_sections,
)

PROPERTIES_SECTION = "docProps/ISolidWorksInformation.xml"
MODEL_SUFFIXES = (".sldprt", ".sldasm")
ISO_SHEETS = {
    "A0": (841, 1189),
    "A1": (594, 841),
    "A2": (420, 594),
    "A3": (297, 420),
    "A4": (210, 297),
}
SIZE_TOLERANCE_MM = 1.0


@dataclass
class Sheet:
    name: str
    width_mm: float
    height_mm: float
    scale: str

    @property
    def paper(self) -> str:
        return paper_name(self.width_mm, self.height_mm)


@dataclass
class View:
    name: str
    sheet: str
    configuration: str
    model: str


@dataclass
class Drawing:
    path: Path
    sheets: list[Sheet] = field(default_factory=list)
    views: list[View] = field(default_factory=list)

    @property
    def models(self) -> list[str]:
        """Model file names in the order they first appear in the views."""
        return list(dict.fromkeys(v.model for v in self.views))


def paper_name(width_mm: float, height_mm: float) -> str:
    """Return the ISO A size and orientation, or the size in millimetres."""
    short, long_ = sorted((width_mm, height_mm))
    for name, (a, b) in ISO_SHEETS.items():
        if abs(short - a) <= SIZE_TOLERANCE_MM and abs(long_ - b) <= SIZE_TOLERANCE_MM:
            orientation = "landscape" if width_mm > height_mm else "portrait"
            return f"{name} {orientation}"
    return f"{width_mm:g} x {height_mm:g} mm"


def _format_number(value: float) -> str:
    return f"{value:g}"


def read_properties(raw: bytes) -> dict[str, str]:
    """Return {property name: text value} from an ISolidWorksInformation.xml section."""
    properties: dict[str, str] = {}
    for elem in _decode_xml(raw).iter():
        if _local(elem.tag) != "property" or not elem.get("name"):
            continue
        value = next(iter(elem), None)
        properties[elem.get("name")] = (value.text or "") if value is not None else ""
    return properties


def parse_sheets(names: str, format_data: str) -> list[Sheet]:
    """Build the sheet list from "SW-All Sheet Names" and "SW-All Sheet Format Data".

    The format data holds, for each sheet, its name followed by the paper size
    code, the width and height in metres and the two terms of the scale.
    """
    sheets = []
    for name in [n for n in names.split("@") if n]:
        match = re.search(
            re.escape(name) + r"@([\d.]+)@([\d.]+)@([\d.]+)@([\d.]+)@([\d.]+)@",
            format_data,
        )
        if match is None:
            sheets.append(Sheet(name, 0.0, 0.0, "unknown"))
            continue
        _, width, height, num, den = (float(x) for x in match.groups())
        sheets.append(
            Sheet(
                name,
                round(width * 1000, 1),
                round(height * 1000, 1),
                f"{_format_number(num)}:{_format_number(den)}",
            )
        )
    return sheets


def parse_views(value: str) -> list[View]:
    """Parse "SW-Config-Model-View-Sheet-List".

    The value is "<count>:@" followed by one group of four fields per view:
    "@configuration@model path@view name@sheet name".
    """
    count_text, sep, rest = value.partition(":")
    if not sep or not count_text.strip().isdigit():
        raise ValueError("unexpected view list format")
    count = int(count_text)
    fields = rest.split("@")[2:]
    if len(fields) < 4 * count:
        raise ValueError("view list is shorter than its declared count")
    views = []
    for i in range(count):
        configuration, model, view, sheet = fields[4 * i:4 * i + 4]
        views.append(View(view, sheet, configuration, PureWindowsPath(model).name))
    return views


def read_drawing(path: Path) -> Drawing:
    raw = read_sections(path.read_bytes()).get(PROPERTIES_SECTION)
    if raw is None:
        raise ValueError(f"{path.name}: no {PROPERTIES_SECTION} section found")
    properties = read_properties(raw)
    drawing = Drawing(path)
    drawing.sheets = parse_sheets(
        properties.get("SW-All Sheet Names", ""),
        properties.get("SW-All Sheet Format Data", ""),
    )
    views = properties.get("SW-Config-Model-View-Sheet-List")
    if views:
        drawing.views = parse_views(views)
    return drawing


def find_model(model: str, folder_files: list[str]) -> tuple[bool, str | None]:
    """Return (present, closest match).

    present is True when a file with the same name is in the folder. Otherwise
    the closest match is the model file of the folder with the same part number
    and file type, if the name has a number and exactly one file matches.
    """
    if _norm(model) in {_norm(f) for f in folder_files}:
        return True, None
    if not re.search(r"\d", Path(model).stem):
        return False, None
    number = _part_number(Path(model).stem)
    suffix = Path(model).suffix.lower()
    candidates = [
        f for f in folder_files
        if Path(f).suffix.lower() == suffix and _part_number(Path(f).stem) == number
    ]
    return False, candidates[0] if len(candidates) == 1 else None


@dataclass
class FolderDrawings:
    folder: Path
    drawings: list[Drawing]
    references: dict[tuple[str, str], tuple[bool, str | None]]

    @property
    def not_found(self) -> list[tuple[str, str]]:
        return [key for key, (present, _) in self.references.items() if not present]


def check_folder(folder: Path) -> FolderDrawings:
    folder_files = sorted(
        p.name for p in folder.iterdir() if p.is_file() and p.suffix.lower() in MODEL_SUFFIXES
    )
    drawing_files = sorted(
        folder.glob("*.[Ss][Ll][Dd][Dd][Rr][Ww]"), key=lambda p: (_part_number(p.stem), p.name)
    )
    drawings = [read_drawing(p) for p in drawing_files]
    references = {
        (d.path.name, model): find_model(model, folder_files)
        for d in drawings
        for model in d.models
    }
    return FolderDrawings(folder, drawings, references)


def _status(present: bool, closest: str | None) -> str:
    if present:
        return "in this folder"
    if closest:
        return f"not in this folder (same part number: {closest})"
    return "not in this folder"


def format_text(report: FolderDrawings) -> str:
    lines = [f"== {report.folder.name} =="]
    if not report.drawings:
        lines.append("No drawings.")
    for d in report.drawings:
        lines.append(f"Drawing: {d.path.name}")
        for s in d.sheets:
            lines.append(f"  sheet {s.name}: {s.paper}, scale {s.scale}")
        for v in d.views:
            lines.append(f"  view {v.name} ({v.sheet}): {v.model} [{v.configuration}]")
        for model in d.models:
            lines.append(f"  model {model}: {_status(*report.references[(d.path.name, model)])}")
    return "\n".join(lines)


def format_markdown(report: FolderDrawings) -> str:
    lines = [f"### {report.folder.name}", ""]
    if not report.drawings:
        return "\n".join(lines + ["No drawings.", ""])
    lines += ["| Drawing | Sheets | Views | Model | Model file |", "|---|---|---|---|---|"]
    for d in report.drawings:
        sheets = "<br>".join(f"{s.name}: {s.paper}, {s.scale}" for s in d.sheets)
        views = "<br>".join(v.name for v in d.views)
        models = "<br>".join(d.models)
        status = "<br>".join(_status(*report.references[(d.path.name, m)]) for m in d.models)
        lines.append(f"| {d.path.name} | {sheets} | {views} | {models} | {status} |")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("folders", nargs="*", help="project folders (default: all)")
    parser.add_argument("--markdown", action="store_true", help="print a Markdown table")
    parser.add_argument("--strict", action="store_true", help="exit 1 if a model file is not in the folder")
    args = parser.parse_args(argv)

    folders = [Path(f) for f in args.folders] or [REPO_ROOT / f for f in DEFAULT_FOLDERS]
    not_found = 0
    for folder in folders:
        report = check_folder(folder)
        print(format_markdown(report) if args.markdown else format_text(report))
        if not args.markdown:
            print()
        not_found += len(report.not_found)
    return 1 if args.strict and not_found else 0


if __name__ == "__main__":
    sys.exit(main())
