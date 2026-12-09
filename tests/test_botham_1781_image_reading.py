"""Pembacaan visual Claude atas folio 36 (Fort Marlborough 1781): berkas gambar ada, pembacaan ditandai bukan transkripsi resmi, perbedaan dengan keterangan2 tercatat.
python3 -B -m unittest tests.test_botham_1781_image_reading -v"""
import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
IMG = ROOT / "docs" / "Sumatra Letters, & c., from Fort Marlborough, 14 ..., 14 Apr 1781 - 8 Sep 1798" / "36"


class ImageReading(unittest.TestCase):
    def test_rows(self):
        R = list(csv.DictReader(open(D / "botham_1781_image_reading.csv", encoding="utf-8")))
        self.assertEqual([r["id"] for r in R], ["BI%02d" % i for i in range(1, 7)])
        for r in R:
            self.assertEqual(r["status"], "PEMBACAAN_VISUAL_CLAUDE")
            self.assertIn("bukan transkripsi resmi", r["caveat"])
            self.assertIn(r["confidence"], {"TINGGI", "SEDANG", "RENDAH"})
            if IMG.exists():
                self.assertTrue((IMG / r["image"].split("/")[-1]).exists(), r["image"])
        self.assertIn("Harries", [r for r in R if r["id"] == "BI06"][0]["reading_text"])
        self.assertIn("Barries", [r for r in R if r["id"] == "BI06"][0]["difference_from_keterangan2"])
        self.assertIn("17th", [r for r in R if r["id"] == "BI04"][0]["reading_text"])

    def test_no_forbidden_words(self):
        for r in csv.DictReader(open(D / "botham_1781_image_reading.csv", encoding="utf-8")):
            self.assertNotRegex((r["note"] + r["caveat"]).lower(), r"(terbukti|dikonfirmasi|membuktikan)")


if __name__ == "__main__":
    unittest.main()
