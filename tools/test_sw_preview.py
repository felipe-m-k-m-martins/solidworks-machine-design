"""Tests for sw_preview.py. Run with: python -m unittest discover -s tools"""

import contextlib
import io
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sw_preview  # noqa: E402
from test_sw_report import make_section  # noqa: E402

REPO = Path(__file__).resolve().parent.parent


def make_png(width: int, height: int) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    pixels = zlib.compress(b"".join(b"\x00" + b"\xff" * width for _ in range(height)))
    return sw_preview.PNG_SIGNATURE + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")


class PngSizeTest(unittest.TestCase):
    def test_size(self):
        self.assertEqual(sw_preview.png_size(make_png(7, 3)), (7, 3))

    def test_not_png(self):
        with self.assertRaises(ValueError):
            sw_preview.png_size(b"GIF89a" + b"\x00" * 20)


class SyntheticFileTest(unittest.TestCase):
    def test_model_and_sheets_in_order(self):
        data = (
            make_section("Images/Sheet_1", make_png(4, 2))
            + make_section("PreviewPNG", make_png(5, 5))
            + make_section("Images/Sheet_0", make_png(3, 2))
        )
        with tempfile.TemporaryDirectory() as tmp:
            drawing = Path(tmp) / "Peca 1 - Teste.SLDDRW"
            drawing.write_bytes(data)
            previews = sw_preview.read_previews(drawing)
        self.assertEqual(sw_preview.png_size(previews.model), (5, 5))
        self.assertEqual([sw_preview.png_size(s) for s in previews.sheets], [(3, 2), (4, 2)])

    def test_file_without_preview_sets_exit_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "project"
            folder.mkdir()
            (folder / "Peca 1 - Teste.SLDPRT").write_bytes(make_section("Header2", b"abc"))
            (folder / "notes.txt").write_text("not a SolidWorks file")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                status = sw_preview.main([str(folder), "--out", str(Path(tmp) / "out")])
            self.assertEqual(status, 1)
            self.assertIn("project/Peca 1 - Teste.SLDPRT", out.getvalue())
            self.assertIn("no preview stored", (Path(tmp) / "out" / "index.md").read_text(encoding="utf-8"))


class RepositoryFilesTest(unittest.TestCase):
    def test_all_files_have_previews(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sw_preview.main(["--out", str(out)]), 0)
            oil = sorted(out.joinpath("oil-pump").glob("*.png"))
            vane = sorted(out.joinpath("vane-compressor").glob("*.png"))
            self.assertEqual(len(oil), 12)
            self.assertEqual(len(vane), 13 + 2 * 4)
            for image in oil + vane:
                self.assertEqual(sw_preview.png_size(image.read_bytes()), (640, 480), image.name)
            index = (out / "index.md").read_text(encoding="utf-8")
            self.assertIn("Vista%20Explodida.SLDDRW%20-%20sheet%201.png", index)

    def test_drawings_have_one_sheet(self):
        for drawing in sorted((REPO / "vane-compressor").glob("*.SLDDRW")):
            self.assertEqual(len(sw_preview.read_previews(drawing).sheets), 1, drawing.name)

    def test_assembly_comes_first(self):
        files = sw_preview.solidworks_files(REPO / "oil-pump")
        self.assertTrue(files[0].name.endswith(".SLDASM"))
        self.assertEqual(files[1].name, "Peca 1 - Corpo.SLDPRT")


if __name__ == "__main__":
    unittest.main()
