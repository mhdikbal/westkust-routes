"""Bagian 14: tabel peristiwa pergantian kepala negeri Indrapura, Priaman, Baros, Tiku 1666-1715 (dipilah dari Tugas 28), ringkasan per kelas dan lapisan,
dan daftar pengecualian beralasan. Aturan terkunci di docs/metode-hipotesis-jabatan-negara.md Bagian 14.
python3 -B -m unittest tests.test_coastal_head_successions_table -v"""
import csv
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
CLASSES = {"ANAK", "SAUDARA", "KEMENAKAN", "KEMENAKAN_MENANTU", "ANAK_DARI_ANAK_PEREMPUAN", "TANPA_KERABAT"}
COLS = ["id", "layer", "negeri", "year", "office", "new_holder", "predecessor", "route_class", "quote", "locator", "note", "flag", "status", "caveat"]


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class CoastalTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = list(csv.DictReader(open(D / "coastal_head_successions_table.csv", encoding="utf-8")))
        cls.S = list(csv.DictReader(open(D / "coastal_head_successions_summary.csv", encoding="utf-8")))
        cls.X = list(csv.DictReader(open(D / "coastal_head_successions_exclusions.csv", encoding="utf-8")))
        cls.T28 = {r["id"]: r for r in csv.DictReader(open(D / "coastal_head_successions_1666_1715.csv", encoding="utf-8"))}

    def test_shape_and_vocab(self):
        self.assertEqual(list(self.R[0]), COLS)
        for r in self.R:
            self.assertIn(r["route_class"], CLASSES, r["id"])
            self.assertIn(r["layer"], {"PRA_TERDAFTAR", "EKSPLORATIF"}, r["id"])
            self.assertIn(r["negeri"], {"INDRAPURA", "PRIAMAN", "BAROS", "TIKU"}, r["id"])
            self.assertIn(r["flag"], {"", "JUGA_BAGIAN_11"}, r["id"])
            self.assertTrue(1666 <= int(r["year"]) <= 1715, r["id"])

    def test_quotes_at_locator(self):
        for r in self.R:
            f, rng = r["locator"].rsplit(":", 1)
            a, b = [int(x) for x in rng.split("-")]
            p = ROOT / f
            if p.exists():
                L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_summary_matches_table(self):
        by_layer = Counter(r["layer"] for r in self.R)
        for s in self.S:
            sub = [r for r in self.R if s["layer"] == "GABUNGAN" or r["layer"] == s["layer"]]
            self.assertEqual(int(s["n"]), len(sub), s)
            self.assertEqual(int(s["count"]), sum(1 for r in sub if r["route_class"] == s["route_class"]), s)
        self.assertEqual(sum(by_layer.values()), len(self.R))

    def test_exclusions_have_reasons_and_known_ids(self):
        self.assertGreaterEqual(len(self.X), 20)
        for x in self.X:
            self.assertIn(x["statement_id"], self.T28, x)
            self.assertTrue(x["reason"].strip(), x)
        used = {r["source_ids"] for r in self.R} if "source_ids" in self.R[0] else set()
        ids_in_table = set()
        for r in self.R:
            ids_in_table.update(re.findall(r"CH\d{3}", r["note"]))
        self.assertFalse(ids_in_table & {x["statement_id"] for x in self.X}, "satu baris tidak boleh sekaligus dikecualikan")

    def test_no_forbidden_claims(self):
        t = " ".join(r["note"] + r["caveat"] for r in self.R).lower() + " ".join(x["reason"] for x in self.X).lower()
        self.assertNotRegex(t, r"(terbukti|dikonfirmasi|membuktikan|dominan\b)")


if __name__ == "__main__":
    unittest.main()
