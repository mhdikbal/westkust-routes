"""Bukti bahwa 'Mamoelia' kemungkinan sebutan kehormatan (Maha Mulia): kutipan harus ada di rentang baris.
python3 -B -m unittest tests.test_epithet_mamoelia"""
import csv, re, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
    def setUp(self):
        for rel in ["docs/DJAJADININGRAT.md", "docs/KerajaanAcehZamanSultanIskandarMuda.md"]:
            if not (R / rel).exists():
                self.skipTest("korpus tidak dilacak git dan tidak ada: " + rel)

    def test_quotes_in_range_and_claims_hedged(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/epithet_mamoelia_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 3)
        norm = lambda s: re.sub(r"\s+", "", s).lower()
        cache = {}
        for r in rows:
            lines = cache.setdefault(r["file"], (R / r["file"]).read_text(encoding="utf-8").split("\n"))
            seg = "".join(lines[int(r["line_start"]) - 1:int(r["line_end"])])
            self.assertIn(norm(r["quote"]), norm(seg), r["id"])
        txt = " ".join(r["claim"] for r in rows).lower()
        self.assertIn("hipotesis", txt)
        self.assertEqual({r["source"] for r in rows}, {"DJAJADININGRAT", "LOMBARD"})
if __name__ == "__main__":
    unittest.main()
