import argparse
import json
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader, PdfWriter
import run_print as r


class AutoTypeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.opts = argparse.Namespace(stop="end", cancel=False)
        self.manifest = self.root / "synthetic.json"
        self.manifest.write_text(json.dumps({"recipients": [
            {"class": "3D", "number": 901, "name": "測試甲"},
            {"class": "3D", "number": 902, "name": "測試乙"}
        ]}), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def make_pdf(self, pages, encrypted=False):
        path = self.root / f"source-{pages}-{encrypted}.pdf"
        writer = PdfWriter()
        for _ in range(pages):
            writer.add_blank_page(width=595, height=842)
        if encrypted:
            writer.encrypt("synthetic")
        writer.write(path)
        return path

    def spec(self, n, **kwargs):
        return dict(pdf=str(self.make_pdf(n)), **{"class": "3D"}, **kwargs)

    def test_default_short_is_a4(self):
        for pages in (1, 2):
            with self.subTest(pages=pages):
                job = r.resolve_spec(self.spec(pages, copies=2), self.opts)
                self.assertEqual((job["type"], job["preset"], job["copies"]),
                                 ("a4", "A4", 2))

    def test_default_long_is_booklet(self):
        for pages in (3, 4, 7):
            with self.subTest(pages=pages):
                job = r.resolve_spec(self.spec(pages, copies=2), self.opts)
                self.assertEqual((job["type"], job["preset"], job["copies"]),
                                 ("booklet", "Booklet", 2))

    def test_explicit_auto_and_whole_class(self):
        job = r.resolve_spec(self.spec(4, type="auto"), self.opts)
        self.assertEqual((job["type"], job["preset"], job["copies"]), ("booklet", "Booklet", 33))

    def test_explicit_a4_and_booklet_override(self):
        a4 = r.resolve_spec(self.spec(4, type="a4", copies=2), self.opts)
        bk = r.resolve_spec(self.spec(2, type="booklet", copies=2), self.opts)
        self.assertEqual(a4["preset"], "A4")
        self.assertEqual(bk["preset"], "Booklet")

    def test_legacy_manual_preset_is_unchanged(self):
        job = r.resolve_spec(self.spec(4, preset="A4", copies=2), self.opts)
        self.assertEqual(job["preset"], "A4")

    def test_personalized_two_pages_merge_once(self):
        jobs = r.expand_personalized(self.spec(2, recipients_file=str(self.manifest)),
                                     self.opts, self.root / "out")
        self.assertEqual(len(jobs), 1)
        self.assertEqual((jobs[0]["preset"], jobs[0]["copies"], jobs[0]["_recipient_count"]),
                         ("A4", 1, 2))
        self.assertEqual(len(PdfReader(jobs[0]["pdf"]).pages), 4)

    def test_personalized_four_pages_separate_booklets(self):
        jobs = r.expand_personalized(self.spec(4, type="auto", recipients_file=str(self.manifest)),
                                     self.opts, self.root / "out")
        self.assertEqual(len(jobs), 2)
        for job in jobs:
            self.assertEqual((job["preset"], job["copies"], job["account"]),
                             ("Booklet", 1, "CLI34"))
            self.assertEqual(len(PdfReader(job["pdf"]).pages), 4)

    def test_invalid_pdf_auto_fails_closed(self):
        invalid = self.root / "invalid.pdf"; invalid.write_text("not a PDF")
        with self.assertRaises(r.RunError):
            r.resolve_spec({"pdf": str(invalid), "class": "3D"}, self.opts)

    def test_empty_and_encrypted_auto_fail_closed(self):
        for path in (self.make_pdf(0), self.make_pdf(2, encrypted=True)):
            with self.subTest(path=path.name), self.assertRaises(r.RunError):
                r.resolve_spec({"pdf": str(path), "class": "3D"}, self.opts)

    def test_auto_conflicting_manual_preset_fails(self):
        with self.assertRaises(r.RunError):
            r.resolve_spec(self.spec(4, type="auto", preset="A4"), self.opts)


if __name__ == "__main__":
    unittest.main()
