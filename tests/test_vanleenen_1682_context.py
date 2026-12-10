"""Konteks 1682-1683 untuk catatan arsip Nationaal Archief inv. 8488 (borgtogten Cambang/Sillida/Indrapura untuk Van Leenen).
python3 -B -m unittest tests.test_vanleenen_1682_context -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class VanLeenen1682(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = list(csv.DictReader(open(D / "vanleenen_1682_context.csv", encoding="utf-8")))
        cls.by = {r["id"]: r for r in cls.R}

    def test_archive_record_marked_unread(self):
        r = self.by["VL01"]
        self.assertEqual((r["source"], r["status"]), ("ARSIP_EKSTERNAL", "KATALOG_ARSIP_BELUM_TERBACA"))
        self.assertIn("1.04.02", r["locator"])
        self.assertIn("8488", r["locator"])
        self.assertIn("belum ada pada korpus kita", r["reading"])

    def test_quotes_at_locator(self):
        for r in self.R:
            if r["source"] == "ARSIP_EKSTERNAL":
                continue
            f, rng = r["locator"].rsplit(":", 1)
            a, b = [int(x) for x in rng.split("-")] if "-" in rng else (int(rng), int(rng))
            p = ROOT / f
            if not p.exists():
                continue
            L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_key_rows(self):
        self.assertIn("Dato Bandhara", self.by["VL05"]["quote"])
        self.assertIn("ouder broeder", self.by["VL05"]["quote"])
        self.assertIn("Cambang", self.by["VL06"]["quote"])
        self.assertEqual(self.by["VL07"]["status"], "PEMBEDA_TEMPAT")
        self.assertIn("dugaan", self.by["VL04"]["reading"])

    def test_no_forbidden_words(self):
        for r in self.R:
            self.assertNotRegex((r["reading"] + r["caveat"]).lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
