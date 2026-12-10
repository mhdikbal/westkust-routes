"""Bagian 13: tabel peristiwa pergantian Panglima Radja / Datou Bandhara Padang 1666-1715 dan ringkasan hitungan per kelas dan lapisan.
Aturan terkunci di docs/metode-hipotesis-jabatan-negara.md Bagian 13; tidak ada klaim dominasi bila n < 10.
python3 -B -m unittest tests.test_padang_office_successions -v"""
import csv
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
CLASSES = {"ANAK", "SAUDARA", "KEMENAKAN", "KEMENAKAN_MENANTU", "ANAK_DARI_ANAK_PEREMPUAN", "TANPA_KERABAT"}
COLS = ["id", "layer", "year", "office", "new_holder", "predecessor", "route_class", "quote", "locator", "note", "status", "caveat"]


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Successions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = list(csv.DictReader(open(D / "padang_office_successions.csv", encoding="utf-8")))
        cls.S = list(csv.DictReader(open(D / "padang_office_successions_summary.csv", encoding="utf-8")))

    def test_shape_vocab_layers(self):
        self.assertEqual(list(self.R[0]), COLS)
        for r in self.R:
            self.assertIn(r["route_class"], CLASSES, r["id"])
            self.assertIn(r["layer"], {"PRA_TERDAFTAR_1666_1697", "EKSPLORATIF_1698_1715"}, r["id"])
            self.assertIn(r["office"], {"PANGLIMA_RADJA_PADANG", "DATOU_BANDHARA_PADANG"}, r["id"])
            self.assertEqual(r["status"], "PERNYATAAN_SUMBER_VOC")
            y = int(r["year"])
            self.assertTrue((1666 <= y <= 1697) == (r["layer"] == "PRA_TERDAFTAR_1666_1697"), r["id"])

    def test_quotes_at_locator(self):
        for r in self.R:
            f, rng = r["locator"].rsplit(":", 1)
            a, b = [int(x) for x in rng.split("-")]
            p = ROOT / f
            if p.exists():
                L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_summary_matches_table(self):
        n_all = len(self.R)
        by = Counter(r["route_class"] for r in self.R)
        for s in self.S:
            if s["layer"] == "GABUNGAN":
                self.assertEqual(int(s["n"]), n_all)
                self.assertEqual(int(s["count"]), by.get(s["route_class"], 0), s)
        lay = Counter(r["layer"] for r in self.R)
        for s in self.S:
            if s["layer"] != "GABUNGAN":
                self.assertEqual(int(s["count"]), sum(1 for r in self.R if r["layer"] == s["layer"] and r["route_class"] == s["route_class"]), s)
                self.assertEqual(int(s["n"]), lay[s["layer"]], s)

    def test_no_dominance_claim_below_ten(self):
        self.assertLess(len(self.R), 10)
        for s in self.S:
            self.assertIn("terlalu kecil", s["reading"])
        t = " ".join(r["note"] + r["caveat"] for r in self.R).lower() + " ".join(s["reading"] for s in self.S).lower()
        self.assertNotRegex(t, r"(dominan|terbukti|dikonfirmasi|membuktikan)")

    def test_key_events(self):
        by = {r["id"]: r for r in self.R}
        self.assertEqual(by["PS01"]["route_class"], "TANPA_KERABAT")
        self.assertEqual(by["PS02"]["route_class"], "KEMENAKAN_MENANTU")
        self.assertEqual(by["PS04"]["route_class"], "SAUDARA")
        self.assertIn("dibunuh", by["PS03"]["note"])
        self.assertEqual(by["PS05"]["office"], "DATOU_BANDHARA_PADANG")


if __name__ == "__main__":
    unittest.main()
