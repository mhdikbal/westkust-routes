"""Songeytrap dan 12 forten di Dagh-Register 1667/1669: kutipan persis; gloss Sungai Tarab = pernyataan peneliti.
python3 -B -m unittest tests.test_songeytrap_12forten_evidence"""
import csv, json, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
    def setUp(self):
        for rel in ["docs/DR/DR1666-1667.md", "docs/DR/DR1668-1669.md"]:
            if not (R / rel).exists():
                self.skipTest("korpus tidak dilacak git dan tidak ada: " + rel)

    def test_quotes_exact_and_gloss_labeled(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/songeytrap_12forten_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 6)
        cache = {}
        for r in rows:
            ln = cache.setdefault(r["volume"], (R / f"docs/DR/{r['volume']}.md").read_text(encoding="utf-8").split("\n"))
            self.assertIn(r["quote"], ln[int(r["line"]) - 1], r["id"])
        g = [x for x in json.loads((R / "data/research/adat_tree/place_glosses.json").read_text(encoding="utf-8"))["glosses"] if x["modern"] == "Sungai Tarab"]
        self.assertEqual(len(g), 1)
        self.assertIn("menurut peneliti", g[0]["note"])
if __name__ == "__main__":
    unittest.main()
