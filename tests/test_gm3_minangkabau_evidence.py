"""Bukti GM III (1655-1674) tentang Minangkabau dan Pantai Barat; "13 forten" tidak ada di GM III. Dilewati bila docs/GM tidak ada.
python3 -B -m unittest tests.test_gm3_minangkabau_evidence"""
import csv, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
    def test_quotes_exact_and_no_13_forten(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/gm3_minangkabau_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 6)
        p = R / "docs/GM/GeneraleMissiven_3.md"
        if not p.exists():
            self.skipTest("docs/GM tidak ada")
        lines = p.read_text(encoding="utf-8").split("\n")
        for r in rows:
            self.assertIn(r["quote"], lines[int(r["line"]) - 1], r["id"])
        txt = "\n".join(lines).lower()
        self.assertNotIn("13 forten", txt); self.assertNotIn("dertien forten", txt)     # istilah itu hanya di Dagh-Register 1667
        self.assertIn("susterszone", rows[-1]["quote"])
if __name__ == "__main__":
    unittest.main()
