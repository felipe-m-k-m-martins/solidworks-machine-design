#!/usr/bin/env python3
"""Read SolidWorks 2015+ files without SolidWorks and report what they contain.

A SolidWorks file from version 2015 onward is a sequence of sections. Each
section starts with the marker 14 00 06 00 08 00, followed by five
little-endian 32-bit fields (checksum, flags, compressed size, uncompressed
size, name length), the section name with the two nibbles of every byte
swapped, and a raw deflate stream.

From those sections this script reads:
  * swXmlContents/COMPINSTANCETREE in assemblies: referenced files, component
    instances and Toolbox configurations;
  * swXmlContents/MATERIALTREE in parts: the assigned material.

It then checks that every non-Toolbox file referenced by an assembly is present
next to it, and lists parts of the folder that no assembly uses.

Only the Python standard library is needed.

Usage:
    python tools/sw_report.py                 # all project folders
    python tools/sw_report.py oil-pump        # one folder
    python tools/sw_report.py --markdown      # Markdown output

Exit status is 1 if an assembly references a project file that is missing.
"""

from __future__ import annotations

import argparse
import re
import struct
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zlib
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath

SECTION_MARKER = bytes.fromhex("140006000800")
HEADER = struct.Struct("<5I")
MAX_NAME_LENGTH = 512
TOOLBOX_PATH_HINT = "solidworks data\\browser"
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FOLDERS = ("oil-pump", "vane-compressor")


def _swap_nibbles(data: bytes) -> bytes:
    return bytes(((b << 4) | (b >> 4)) & 0xFF for b in data)


def read_sections(data: bytes) -> dict[str, bytes]:
    """Return {section name: decompressed content}.

    Candidate headers whose stream does not inflate to the declared size are
    skipped. When a name appears more than once, the last valid one is kept.
    """
    sections: dict[str, bytes] = {}
    for match in re.finditer(re.escape(SECTION_MARKER), data):
        start = match.end()
        if start + HEADER.size > len(data):
            continue
        _, _, packed, unpacked, name_len = HEADER.unpack_from(data, start)
        if not 0 < name_len <= MAX_NAME_LENGTH:
            continue
        name_start = start + HEADER.size
        payload_start = name_start + name_len
        payload = data[payload_start:payload_start + packed]
        if len(payload) != packed:
            continue
        try:
            content = zlib.decompressobj(-zlib.MAX_WBITS).decompress(payload)
        except zlib.error:
            continue
        if len(content) != unpacked:
            continue
        name = _swap_nibbles(data[name_start:payload_start]).decode("latin-1")
        sections[name] = content
    return sections


def _decode_xml(raw: bytes) -> ET.Element:
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        text = raw.decode("utf-16")
    else:
        text = raw.decode("utf-8-sig")
    text = re.sub(r"^<\?xml[^>]*\?>", "", text.lstrip())
    return ET.fromstring(text)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _norm(name: str) -> str:
    return unicodedata.normalize("NFC", name).casefold()


@dataclass
class Component:
    name: str
    file_name: str
    toolbox: bool
    configuration: str
    instances: int


@dataclass
class Assembly:
    path: Path
    components: list[Component] = field(default_factory=list)

    @property
    def referenced_files(self) -> set[str]:
        return {c.file_name for c in self.components}


def read_assembly(path: Path) -> Assembly:
    sections = read_sections(path.read_bytes())
    raw = sections.get("swXmlContents/COMPINSTANCETREE")
    if raw is None:
        raise ValueError(f"{path.name}: no component tree section found")
    root = _decode_xml(raw)

    files: dict[str, str] = {}
    models: dict[str, tuple[str, str]] = {}
    references: Counter[str] = Counter()
    for elem in root.iter():
        tag = _local(elem.tag)
        if tag == "swFile":
            files[elem.get("id")] = elem.get("swPath", "")
        elif tag == "swModel" and elem.get("swFileRef"):
            models[elem.get("id")] = (
                elem.get("swFileRef"),
                elem.get("swConfigurationName", ""),
            )
        elif tag == "swReference" and elem.get("swSuppressed", "NO") == "NO":
            references[elem.get("swModelRef")] += 1

    assembly = Assembly(path)
    for model_id, count in references.items():
        if model_id not in models:
            continue
        file_ref, configuration = models[model_id]
        full_path = files.get(file_ref, "")
        file_name = PureWindowsPath(full_path).name
        assembly.components.append(
            Component(
                name=PureWindowsPath(full_path).stem,
                file_name=file_name,
                toolbox=TOOLBOX_PATH_HINT in full_path.casefold(),
                configuration=configuration,
                instances=count,
            )
        )
    assembly.components.sort(key=lambda c: (c.toolbox, _part_number(c.name), c.configuration))
    return assembly


def read_material(path: Path) -> str | None:
    raw = read_sections(path.read_bytes()).get("swXmlContents/MATERIALTREE")
    if raw is None:
        return None
    for elem in _decode_xml(raw).iter():
        if _local(elem.tag) == "material" and elem.get("name"):
            return elem.get("name").split("|", 1)[-1]
    return None


def _part_number(name: str) -> int:
    match = re.search(r"(\d+)", name)
    return int(match.group(1)) if match else 10**6


@dataclass
class FolderReport:
    folder: Path
    assemblies: list[Assembly]
    materials: dict[str, str | None]
    missing: list[tuple[str, str]]
    unused: list[str]


def check_folder(folder: Path) -> FolderReport:
    local_files = {_norm(p.name): p.name for p in folder.iterdir() if p.is_file()}
    assemblies = [read_assembly(p) for p in sorted(folder.glob("*.[Ss][Ll][Dd][Aa][Ss][Mm]"))]
    parts = sorted(folder.glob("*.[Ss][Ll][Dd][Pp][Rr][Tt]"), key=lambda p: _part_number(p.stem))
    materials = {p.name: read_material(p) for p in parts}

    missing: list[tuple[str, str]] = []
    used: set[str] = set()
    for assembly in assemblies:
        for comp in assembly.components:
            if comp.toolbox:
                continue
            key = _norm(comp.file_name)
            used.add(key)
            if key not in local_files:
                missing.append((assembly.path.name, comp.file_name))
    unused = [p.name for p in parts if _norm(p.name) not in used]
    return FolderReport(folder, assemblies, materials, missing, unused)


def format_text(report: FolderReport) -> str:
    lines = [f"== {report.folder.name} =="]
    for assembly in report.assemblies:
        lines.append(f"Assembly: {assembly.path.name}")
        for c in assembly.components:
            if c.toolbox:
                lines.append(f"  {c.instances:>3} x {c.name} [Toolbox, {c.configuration}]")
            else:
                lines.append(f"  {c.instances:>3} x {c.name}")
        total = sum(c.instances for c in assembly.components)
        lines.append(f"  total component instances: {total}")
    lines.append("Part materials:")
    for name, material in report.materials.items():
        lines.append(f"  {name}: {material or 'not assigned'}")
    lines.append("Missing referenced files: " + (", ".join(f for _, f in report.missing) or "none"))
    lines.append("Parts not used by any assembly: " + (", ".join(report.unused) or "none"))
    return "\n".join(lines)


def format_markdown(report: FolderReport) -> str:
    lines = [f"### {report.folder.name}", ""]
    for assembly in report.assemblies:
        lines += [f"`{assembly.path.name}`", "", "| Component | Instances | Source |", "|---|---|---|"]
        for c in assembly.components:
            source = f"Toolbox ({c.configuration})" if c.toolbox else "this folder"
            lines.append(f"| {c.name} | {c.instances} | {source} |")
        lines.append("")
    lines += ["| Part file | Material |", "|---|---|"]
    for name, material in report.materials.items():
        lines.append(f"| {name} | {material or 'not assigned'} |")
    lines += [
        "",
        "Missing referenced files: " + (", ".join(f for _, f in report.missing) or "none"),
        "",
        "Parts not used by any assembly: " + (", ".join(report.unused) or "none"),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("folders", nargs="*", help="project folders (default: all)")
    parser.add_argument("--markdown", action="store_true", help="print Markdown tables")
    args = parser.parse_args(argv)

    folders = [Path(f) for f in args.folders] or [REPO_ROOT / f for f in DEFAULT_FOLDERS]
    status = 0
    for folder in folders:
        report = check_folder(folder)
        print(format_markdown(report) if args.markdown else format_text(report))
        if not args.markdown:
            print()
        if report.missing:
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
