"""Basa Ampek Balai dalam Generale Missiven III-VII (surat 1671-1714 dan catatan editor): kutipan harus ada di rentang baris (spasi diabaikan).
Dilewati bila docs/GM tidak ada. python3 -B -m unittest tests.test_basa_ampek_balai_gm_evidence"""
import csv, re, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
    def test_quotes_in_range(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/basa_ampek_balai_gm_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 5)
        norm = lambda s: re.sub(r"\s+", "", s).lower()
        cache = {}
        for r in rows:
            p = R / r["file"]
            if not p.exists():
                self.skipTest("docs/GM tidak ada")
            lines = cache.setdefault(r["file"], p.read_text(encoding="utf-8").split("\n"))
            self.assertIn(norm(r["quote"]), norm("".join(lines[int(r["line_start"]) - 1:int(r["line_end"])])), r["id"])
        txt = " ".join(r["claim"] for r in rows)
        self.assertIn("hoofdbandhares", txt)
        self.assertIn("catatan editor".lower(), (txt + " " + " ".join(r["header"] for r in rows)).lower())   # catatan Coolhaas dibedakan dari teks surat
if __name__ == "__main__":
    unittest.main()
