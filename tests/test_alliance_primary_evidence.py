"""Bukti primer struktur Songypagou/Banda X (DR1663, DR1673, Vogel): kutipan persis di baris yang disebut.
Baris GM tidak diuji di sini (butuh indeks korpus, bukan berkas terlacak).
python3 -B -m unittest tests.test_alliance_primary_evidence"""
import csv, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
SRC = {"DR1663": "docs/DR/DR1663.md", "DR1664": "docs/DR/DR1664.md", "DR1665": "docs/DR/DR1665.md", "DR1666-1667": "docs/DR/DR1666-1667.md",
       "DR1673": "docs/DR/DR1673.md", "VOGEL": "docs/bsb10468472.txt", "HetPainanschContract": "docs/HetPainanschContract.md", "CD2": "docs/cd/CD2.md"}
class T(unittest.TestCase):
    def setUp(self):
        for rel in SRC.values():
            if not (R / rel).exists():
                self.skipTest("korpus tidak dilacak git dan tidak ada: " + rel)

    def test_quotes_exact(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/alliance_primary_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 35)
        cache = {}
        n = 0
        for r in rows:
            if r["volume"] not in SRC:
                continue
            ln = cache.setdefault(r["volume"], (R / SRC[r["volume"]]).read_text(encoding="utf-8").split("\n"))
            self.assertIn(r["quote"], ln[int(r["line"]) - 1], r["id"]); n += 1
            self.assertTrue(r["claim"].strip())
        self.assertEqual(n, 33)
if __name__ == "__main__":
    unittest.main()
