"""Uji hari-bulan-tahun pada tanggal lengkap Tambo Inderapura: perhitungan dapat diulang; lapisan 1930-an konsisten, tanggal abad ke-17 tidak;
kecocokan bukan bukti peristiwa; tidak ada klaim terkonfirmasi.
python3 -B -m unittest tests.test_tambo_weekday_tests -v"""
import csv
import datetime
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
TAMBO = ROOT / "docs" / "TAMBO INDERAPURA_2023.md"
DOC = (ROOT / "docs" / "peta-gejala-tambo-inderapura.md").read_text(encoding="utf-8")
ID = {0: "Senin", 1: "Selasa", 2: "Rabu", 3: "Kamis", 4: "Jumat", 5: "Sabtu", 6: "Minggu"}


def _n(s):
    return re.sub(r"\s+", "", s).lower()


def _isl_jd(y, m, d):
    return d + math.ceil(29.5 * (m - 1)) + (y - 1) * 354 + math.floor((3 + 11 * y) / 30) + 1948439.5 - 1


def _isl_wd(y, m, d):
    return ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"][int(_isl_jd(y, m, d) + 1.5) % 7]


class WeekdayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(D / "tambo_weekday_tests.csv", encoding="utf-8", newline="") as fh:
            cls.R = list(csv.DictReader(fh))
        cls.by = {r["id"]: r for r in cls.R}

    def test_shape_and_vocab(self):
        self.assertEqual(list(self.R[0]), ["id", "naskah_page", "line_start", "line_end", "quote", "weekday_stated", "date_stated", "year_basis", "computed", "result", "caveat"])
        self.assertEqual(len(self.R), 7)
        for r in self.R:
            self.assertIn(r["result"], {"COCOK", "SELISIH_1_HARI", "TIDAK_COCOK"}, r["id"])
            self.assertIn("tidak membuktikan peristiwanya benar", r["caveat"], r["id"])

    def test_quotes_on_lines(self):
        if not TAMBO.exists():
            self.skipTest("naskah tidak ada")
        L = TAMBO.read_text(encoding="utf-8").split("\n")
        for r in self.R:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_recompute_gregorian_rows(self):
        dates = {"DW01": (1936, 3, 14), "DW02": (1936, 3, 17), "DW03": (1936, 3, 19), "DW04": (1936, 3, 20), "DW05": (1935, 4, 3), "DW06": (1936, 9, 25)}
        for k, ymd in dates.items():
            comp = ID[datetime.date(*ymd).weekday()]
            expected = "COCOK" if comp == self.by[k]["weekday_stated"] else "SELISIH_1_HARI"
            self.assertEqual(self.by[k]["result"], expected, k)
        self.assertEqual(self.by["DW05"]["result"], "SELISIH_1_HARI")           # 3 April 1935 = Rabu, tertulis Kamis malam Jumat

    def test_hijri_cross_check_1936_and_1660(self):
        self.assertEqual(_isl_wd(1355, 7, 9), "Jumat")                            # 9 Rajab 1355 H = Jumat (25 September 1936)
        self.assertIn("1936-09-25 hari Jumat", self.by["DW06"]["computed"])
        self.assertEqual(self.by["DW07"]["result"], "TIDAK_COCOK")
        self.assertEqual(_isl_wd(1070, 5, 17), "Jumat")
        self.assertEqual(_isl_wd(1071, 5, 17), "Selasa")

    def test_document_summary(self):
        cnt = {k: sum(1 for r in self.R if r["result"] == k) for k in ("COCOK", "SELISIH_1_HARI", "TIDAK_COCOK")}
        self.assertIn(f"{cnt['COCOK']} cocok, {cnt['SELISIH_1_HARI']} selisih satu hari, {cnt['TIDAK_COCOK']} tidak cocok", DOC)
        self.assertNotRegex(DOC.lower(), r"\b(terbukti|dikonfirmasi|membuktikan)\b")


if __name__ == "__main__":
    unittest.main()
