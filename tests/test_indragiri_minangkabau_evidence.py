"""Bukti hubungan Indragiri-Minangkabau 1664-1683: kutipan persis; tidak ada klaim Pagaruyung tanpa teks.
python3 -B -m unittest tests.test_indragiri_minangkabau_evidence"""
import csv, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
SRC = {"DR1664": "docs/DR/DR1664.md", "DR1666-1667": "docs/DR/DR1666-1667.md", "DR1677": "docs/DR/DR1677.md", "DR1678": "docs/DR/DR1678.md",
       "DR1680": "docs/DR/DR1680.md", "DR1668-1669": "docs/DR/DR1668-1669.md", "CD3": "docs/cd/CD3.md"}
class T(unittest.TestCase):
    def setUp(self):
        for rel in SRC.values():
            if not (R / rel).exists():
                self.skipTest("korpus tidak dilacak git dan tidak ada: " + rel)

    def test_quotes_exact(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/indragiri_minangkabau_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 9)
        cache = {}
        for r in rows:
            ln = cache.setdefault(r["volume"], (R / SRC[r["volume"]]).read_text(encoding="utf-8").split("\n"))
            self.assertIn(r["quote"], ln[int(r["line"]) - 1], r["id"])
        self.assertNotIn("pagaruyung", " ".join(r["quote"] + r["claim"] for r in rows).lower())
        self.assertEqual({r["kind"] for r in rows}, {"PERANG", "DAGANG", "JANG_DE_PERTUAN_INDRAGIRI", "KONTRAK"})
if __name__ == "__main__":
    unittest.main()
