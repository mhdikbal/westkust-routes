"""Kontrak Padang 29 Agustus 1680 (CD3 CDXXXIX): raja Agmet-chia sudah wafat, empat bandares berperang; kutipan harus ada di rentang baris.
python3 -B -m unittest tests.test_cd3_1680_contract_evidence"""
import csv, re, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
    def test_quotes_in_range(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/cd3_1680_contract_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 5)
        p = R / "docs/cd/CD3.md"
        if not p.exists():
            self.skipTest("docs/cd tidak ada")
        lines = p.read_text(encoding="utf-8").split("\n")
        norm = lambda s: re.sub(r"\s+", "", s).lower()
        for r in rows:
            self.assertIn(norm(r["quote"]), norm("".join(lines[int(r["line_start"]) - 1:int(r["line_end"])])), r["id"])
        c2 = [r for r in rows if r["id"] == "CD02"][0]["claim"]
        self.assertIn("1683", c2); self.assertIn("belum ada penyelesaian", c2)
if __name__ == "__main__":
    unittest.main()
