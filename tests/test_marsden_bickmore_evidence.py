"""Marsden 1811 dan Bickmore 1868 tentang kematian "sultan Alif" 1680 dan tiga pangeran: kutipan di rentang baris; dilewati bila docs tidak ada.
python3 -B -m unittest tests.test_marsden_bickmore_evidence"""
import csv, re, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
    def test_quotes_and_hedged_alif(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/marsden_bickmore_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 4)
        norm = lambda s: re.sub(r"\s+", "", s).lower()
        cache = {}
        for r in rows:
            p = R / r["file"]
            if not p.exists():
                self.skipTest("docs tidak ada")
            lines = cache.setdefault(r["file"], p.read_text(encoding="utf-8").split("\n"))
            self.assertIn(norm(r["quote"]), norm("".join(lines[int(r["line_start"]) - 1:int(r["line_end"])])), r["id"])
        mb03 = [r for r in rows if r["id"] == "MB03"][0]
        self.assertIn("hanya dugaan", mb03["claim"])                       # 'Alif' = gelar tradisi tiga bersaudara; kaitan dengan 1680 tidak dinyatakan
        self.assertIn("Tidak ada sumber", [r for r in rows if r["id"] == "MB01"][0]["claim"])
if __name__ == "__main__":
    unittest.main()
