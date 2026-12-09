"""Fakta kodikologi Tambo Inderapura: pernyataan editor dan pengakuan naskah dipisah lapisannya; kutipan ada pada baris;
penjelasan naskah tentang urutan yang melompat dicatat; tidak ada penetapan tarikh dari bahan ini.
python3 -B -m unittest tests.test_tambo_inderapura_codicology -v"""
import csv
import datetime
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "tambo_inderapura_codicology.csv"
TAMBO = ROOT / "docs" / "TAMBO INDERAPURA_2023.md"
COLS = ["id", "layer", "fact_type", "naskah_page", "line_start", "line_end", "quote", "note"]


def _n(s):
    return re.sub(r"\s+", "", s).lower()


class Codicology(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        cls.by = {r["id"]: r for r in cls.rows}

    def test_shape_and_layers(self):
        self.assertEqual(list(self.rows[0]), COLS)
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        for r in self.rows:
            self.assertIn(r["layer"], {"PENGANTAR_EDITOR", "NASKAH"}, r["id"])
            a = int(r["line_start"])
            if r["layer"] == "NASKAH":
                self.assertTrue(435 <= a <= 9371 and r["naskah_page"], r["id"])
            else:
                self.assertTrue(38 <= a <= 433 and r["naskah_page"] == "", r["id"])

    def test_quotes_at_locator(self):
        if not TAMBO.exists():
            self.skipTest("naskah tidak ada")
        L = TAMBO.read_text(encoding="utf-8").split("\n")
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_manuscript_admissions_present(self):
        self.assertEqual(self.by["KD06"]["naskah_page"], "252")                         # salinan kesebelas
        self.assertIn("melopat-lompat", self.by["KD08"]["quote"])                       # urutan melompat saat menyalin
        self.assertIn("penjelasan langsung dari naskah", self.by["KD08"]["note"])
        self.assertIn("disampir", self.by["KD09"]["quote"])
        self.assertEqual(self.by["KD11"]["fact_type"], "CATATAN_1936")

    def test_diary_date_is_1936_by_weekday(self):
        self.assertEqual(datetime.date(1936, 3, 19).weekday(), 3)                       # Kamis
        self.assertNotEqual(datetime.date(1935, 3, 19).weekday(), 3)
        self.assertIn("1936 (1935: Selasa)", self.by["KD11"]["note"])

    def test_no_dating_of_the_original_text(self):
        for r in self.rows:
            self.assertNotRegex(r["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan)", r["id"])
        self.assertIn("usia teks asal tidak ditetapkan", self.by["KD04"]["note"])
        self.assertIn("perkiraan editor", self.by["KD03"]["note"].lower())


if __name__ == "__main__":
    unittest.main()
