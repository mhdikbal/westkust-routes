"""Uji pola 'empat raja': dua formula terpisah (Indrapura: sultan + raja + 20 raetsheeren; Banda X: 4 Coningen); komposisi berubah antar tahun;
empat nama hadir bersama hanya pada 1673 (surat dan balasan VOC); tidak ada kesimpulan 'konstan' atau klaim identitas.
python3 -B -m unittest tests.test_empat_raja_pola -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "empat_raja_pola.csv"
COLS = ["id", "formula", "year", "source_type", "file", "line_start", "line_end", "quote", "composition", "note"]


def _n(s):
    return re.sub(r"\s+", "", s.replace("- ", "")).lower()


class EmpatRajaPola(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        cls.by = {r["id"]: r for r in cls.rows}

    def test_shape(self):
        self.assertEqual(list(self.rows[0]), COLS)
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        self.assertEqual({r["formula"] for r in self.rows}, {"INDRAPURA_SULTAN_RAJA_20_RAETSHEEREN", "BANDA_X_EMPAT_CONINGEN"})
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(COLS))

    def test_quotes_at_locator(self):
        for r in self.rows:
            p = ROOT / r["file"]
            if not p.exists():
                self.skipTest(f"korpus tidak ada: {r['file']}")
            L = p.read_text(encoding="utf-8").split("\n")
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_four_names_together_only_in_1673(self):
        four = [r for r in self.rows if r["formula"].startswith("INDRAPURA") and len([x for x in r["composition"].split(";") if x.strip()]) >= 4]
        self.assertEqual({r["year"] for r in four}, {"1663", "1673"})
        full = [r for r in four if r["year"] == "1673"]
        self.assertEqual({r["source_type"] for r in full}, {"SURAT_PIHAK_LOKAL", "BALASAN_VOC"})   # VOC memakai formula yang sama
        self.assertNotIn("Seleman", self.by["FK01"]["composition"])                                # 1663: komposisi lain (ada Maradja)

    def test_composition_varies_across_years(self):
        comps = {r["year"]: r["composition"] for r in self.rows if r["formula"].startswith("INDRAPURA")}
        self.assertGreaterEqual(len({v for v in comps.values()}), 5)
        self.assertNotIn("Malafarcha", self.by["FK04"]["composition"])                              # 1670-1671 tanpa Malafarcha

    def test_banda_x_four_kings_separate_from_indrapura(self):
        self.assertIn("terpisah dari Sulthan Mahometebia", self.by["FK08"]["note"])
        self.assertIn("bukan Indrapura", self.by["FK08"]["note"])
        self.assertIn("tidak independen dari DR", self.by["FK11"]["note"])

    def test_no_constancy_or_identity_claims(self):
        for r in self.rows:
            self.assertNotRegex((r["note"] + r["composition"]).lower(), r"(selalu empat|tetap empat|adalah orang yang sama|identik dengan)", r["id"])
        self.assertIn("tidak ditautkan", self.by["FK03"]["note"])                                    # Malasharsa vs Malafarcha


if __name__ == "__main__":
    unittest.main()
