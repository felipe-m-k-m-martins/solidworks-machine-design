"""Tests for sw_drawings.py. Run with: python -m unittest discover -s tools"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sw_drawings  # noqa: E402
from test_sw_report import make_section  # noqa: E402

REPO = Path(__file__).resolve().parent.parent


def make_properties(values: dict[str, str]) -> bytes:
    props = "".join(
        f'<property name="{name}" pid="{i}"><vt:lpstr>{value}</vt:lpstr></property>'
        for i, (name, value) in enumerate(values.items(), start=3)
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/SolidworksInformation-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        f'<propertySection xmlns="" name="UserDefinedProperties">{props}</propertySection></Properties>'
    )
    return make_section(sw_drawings.PROPERTIES_SECTION, xml.encode("utf-8"))


class PaperNameTest(unittest.TestCase):
    def test_iso_sizes(self):
        self.assertEqual(sw_drawings.paper_name(210, 297), "A4 portrait")
        self.assertEqual(sw_drawings.paper_name(420, 297), "A3 landscape")
        self.assertEqual(sw_drawings.paper_name(841.5, 594), "A1 landscape")

    def test_other_size(self):
        self.assertEqual(sw_drawings.paper_name(279.4, 215.9), "279.4 x 215.9 mm")


class ParserTest(unittest.TestCase):
    def test_sheets(self):
        data = (
            "S1@7.000000@0.210000@0.297000@2.000000@1.000000@0.000000@x.slddrt@12.000000@1.000000@@"
            "S2@8.000000@0.420000@0.297000@1.000000@10.000000@0.000000@y.slddrt@12.000000@1.000000@@"
        )
        sheets = sw_drawings.parse_sheets("S1@S2@", data)
        self.assertEqual([(s.name, s.paper, s.scale) for s in sheets],
                         [("S1", "A4 portrait", "2:1"), ("S2", "A3 landscape", "1:10")])

    def test_sheet_without_format_data(self):
        self.assertEqual(sw_drawings.parse_sheets("S1@", "")[0].scale, "unknown")

    def test_views(self):
        value = "2:@@Default@D:\\a\\Part 1.SLDPRT@View1@S1@Default@D:\\a\\Asm.SLDASM@View2@S2"
        views = sw_drawings.parse_views(value)
        self.assertEqual([(v.name, v.sheet, v.model) for v in views],
                         [("View1", "S1", "Part 1.SLDPRT"), ("View2", "S2", "Asm.SLDASM")])

    def test_views_bad_format(self):
        with self.assertRaises(ValueError):
            sw_drawings.parse_views("@@Default@a.SLDPRT@V@S")
        with self.assertRaises(ValueError):
            sw_drawings.parse_views("2:@@Default@a.SLDPRT@V@S")

    def test_find_model(self):
        files = ["Peca 1 - Tampa.SLDPRT", "Peca 2 - Eixo.SLDPRT", "Montagem.SLDASM"]
        self.assertEqual(sw_drawings.find_model("peca 1 - tampa.sldprt", files), (True, None))
        self.assertEqual(sw_drawings.find_model("Peça 1_Tampo.SLDPRT", files), (False, "Peca 1 - Tampa.SLDPRT"))
        self.assertEqual(sw_drawings.find_model("Other.SLDASM", files), (False, None))


class SyntheticFolderTest(unittest.TestCase):
    def test_folder(self):
        properties = {
            "SW-All Sheet Names": "Sheet1@",
            "SW-All Sheet Format Data": "Sheet1@7.0@0.21@0.297@1.0@1.0@0.0@t.slddrt@12.0@1.0@@",
            "SW-Config-Model-View-Sheet-List": "1:@@Default@C:\\x\\Part 3 - Old.SLDPRT@View1@Sheet1",
        }
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "Part 3 - New.SLDPRT").write_bytes(b"")
            (folder / "Part 3.SLDDRW").write_bytes(b"\x00" + make_properties(properties))
            report = sw_drawings.check_folder(folder)
            self.assertEqual(report.not_found, [("Part 3.SLDDRW", "Part 3 - Old.SLDPRT")])
            text = sw_drawings.format_text(report)
            self.assertIn("sheet Sheet1: A4 portrait, scale 1:1", text)
            self.assertIn("same part number: Part 3 - New.SLDPRT", text)
            self.assertNotIn("C:\\x", text)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sw_drawings.main([str(folder)]), 0)
                self.assertEqual(sw_drawings.main([str(folder), "--strict"]), 1)

    def test_missing_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            drawing = Path(tmp) / "Empty.SLDDRW"
            drawing.write_bytes(make_section("Header2", b"abc"))
            with self.assertRaises(ValueError):
                sw_drawings.read_drawing(drawing)


class RepositoryFilesTest(unittest.TestCase):
    def test_vane_compressor_drawings(self):
        report = sw_drawings.check_folder(REPO / "vane-compressor")
        by_name = {d.path.stem: d for d in report.drawings}
        self.assertEqual(len(report.drawings), 4)
        exploded = by_name["Vista Explodida"]
        self.assertEqual([(s.paper, s.scale) for s in exploded.sheets], [("A3 landscape", "1:10")])
        self.assertEqual(exploded.models, ["Montagem.SLDASM"])
        self.assertEqual(report.references[("Vista Explodida.SLDDRW", "Montagem.SLDASM")], (True, None))
        for drawing in report.drawings:
            self.assertTrue(drawing.sheets)
            self.assertTrue(drawing.views)

    def test_oil_pump_has_no_drawings(self):
        self.assertEqual(sw_drawings.check_folder(REPO / "oil-pump").drawings, [])


if __name__ == "__main__":
    unittest.main()
