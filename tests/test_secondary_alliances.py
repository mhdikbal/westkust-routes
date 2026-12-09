"""Kandidat aliansi dari De Leeuw 1926 (sumber sekunder): kutipan harus persis ada di baris yang disebut.
python3 -B -m unittest tests.test_secondary_alliances"""
import csv, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
    def setUp(self):
        for rel in ["docs/HetPainanschContract.md"]:
            if not (R / rel).exists():
                self.skipTest("korpus tidak dilacak git dan tidak ada: " + rel)

    def test_quotes_exact_and_layers(self):
        lines = (R / "docs/HetPainanschContract.md").read_text(encoding="utf-8").split("\n")
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/secondary_alliances_deleeuw1926.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 76)
        self.assertEqual(len({r["id"] for r in rows}), 76)
        for r in rows:
            self.assertIn(r["quote"], lines[int(r["line_start"]) - 1], r["id"])
            self.assertIn(r["confidence"], ("HIGH", "MEDIUM", "LOW"))
            self.assertTrue(r["source_layer"].strip())
if __name__ == "__main__":
    unittest.main()
