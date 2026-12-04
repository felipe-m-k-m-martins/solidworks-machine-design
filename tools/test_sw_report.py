"""Tests for sw_report.py. Run with: python -m unittest discover -s tools"""

import struct
import sys
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sw_report  # noqa: E402

REPO = Path(__file__).resolve().parent.parent


def make_section(name: str, content: bytes) -> bytes:
    compressor = zlib.compressobj(level=6, wbits=-zlib.MAX_WBITS)
    packed = compressor.compress(content) + compressor.flush()
    raw_name = sw_report._swap_nibbles(name.encode("latin-1"))
    header = struct.pack("<5I", 0, 0, len(packed), len(content), len(raw_name))
    return sw_report.SECTION_MARKER + header + raw_name + packed


class SectionReaderTest(unittest.TestCase):
    def test_round_trip(self):
        data = b"\x00junk" + make_section("Header2", b"abc") + make_section("swXmlContents/X", b"<a/>" * 50)
        sections = sw_report.read_sections(data)
        self.assertEqual(sections["Header2"], b"abc")
        self.assertEqual(sections["swXmlContents/X"], b"<a/>" * 50)

    def test_invalid_stream_is_skipped(self):
        broken = sw_report.SECTION_MARKER + struct.pack("<5I", 0, 0, 4, 10, 1) + b"\x00" + b"\xff" * 4
        self.assertEqual(sw_report.read_sections(broken + make_section("A", b"ok")), {"A": b"ok"})

    def test_truncated_header_is_skipped(self):
        self.assertEqual(sw_report.read_sections(sw_report.SECTION_MARKER + b"\x01\x02"), {})


class SyntheticAssemblyTest(unittest.TestCase):
    TREE = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<swSolidWorks xmlns="http://www.solidworks.com/sw2003/schema"><swHeader>'
        '<swFile id="1" swDocType="PART" swPath="D:\\x\\Peca 1 - Corpo.SLDPRT"/>'
        '<swFile id="2" swDocType="PART" swPath="C:\\SOLIDWORKS Data\\browser\\ISO\\screw_iso.sldprt"/>'
        '</swHeader><swModelList>'
        '<swModel id="10" swFileRef="1" swConfigurationName="Default"/>'
        '<swModel id="11" swFileRef="2" swConfigurationName="M4x10"/>'
        '<swModel id="12" swName="Asm"><swReference swModelRef="10" swSuppressed="NO"/>'
        '<swReference swModelRef="11" swSuppressed="NO"/><swReference swModelRef="11" swSuppressed="NO"/>'
        '<swReference swModelRef="11" swSuppressed="YES"/></swModel>'
        '</swModelList></swSolidWorks>'
    )

    def test_components_and_toolbox(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            asm = Path(tmp) / "Asm.SLDASM"
            asm.write_bytes(make_section("swXmlContents/COMPINSTANCETREE", self.TREE.encode()))
            result = sw_report.read_assembly(asm)
            comps = {(c.name, c.toolbox): c.instances for c in result.components}
            self.assertEqual(comps, {("Peca 1 - Corpo", False): 1, ("screw_iso", True): 2})

            report = sw_report.check_folder(Path(tmp))
            self.assertEqual(report.missing, [("Asm.SLDASM", "Peca 1 - Corpo.SLDPRT")])


class RepositoryFilesTest(unittest.TestCase):
    def test_oil_pump(self):
        report = sw_report.check_folder(REPO / "oil-pump")
        self.assertEqual(report.missing, [])
        self.assertEqual(report.unused, [])
        (assembly,) = report.assemblies
        own = [c for c in assembly.components if not c.toolbox]
        toolbox = [c for c in assembly.components if c.toolbox]
        self.assertEqual(len(own), 11)
        self.assertEqual(sum(c.instances for c in toolbox), 7)
        self.assertTrue(all("hexalobular socket cheese head" in c.name for c in toolbox))
        self.assertEqual(report.materials["Peca 1 - Corpo.SLDPRT"], "Ferro fundido cinza")

    def test_vane_compressor(self):
        report = sw_report.check_folder(REPO / "vane-compressor")
        self.assertEqual(report.missing, [])
        self.assertEqual(report.unused, ["Peca 12 - Mola.SLDPRT"])
        self.assertEqual(len(report.materials), 12)
        self.assertIsNone(report.materials["Peca 3 - Guarnicao.SLDPRT"])
        self.assertEqual(report.materials["Peca 11 - Palheta.SLDPRT"], "Thornel Mat VMA")
        (assembly,) = report.assemblies
        counts = {c.name: c.instances for c in assembly.components if not c.toolbox}
        self.assertEqual(counts["Peca 9 - Bico"], 2)
        self.assertEqual(counts["Peca 8 - Guarnicao"], 2)
        self.assertTrue(any(c.toolbox and "socket head cap screw" in c.name for c in assembly.components))

    def test_main_exit_status(self):
        import contextlib
        import io

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sw_report.main([]), 0)
            self.assertEqual(sw_report.main(["--markdown"]), 0)


if __name__ == "__main__":
    unittest.main()
