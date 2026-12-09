"""Bukti Tigablas Cottas di GM IV (1683-1684) dan GM VIII-X (1727-1740-an): kutipan persis; berkas docs/GM tidak dilacak git, tes dilewati bila tidak ada.
python3 -B -m unittest tests.test_tigablas_cottas_evidence"""
import csv, re, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
    def test_quotes_exact(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/tigablas_cottas_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 8)
        cache = {}
        for r in rows:
            p = R / r["file"]
            if not p.exists():
                self.skipTest("berkas GM tidak ada")
            lines = cache.setdefault(r["file"], p.read_text(encoding="utf-8").split("\n"))
            t = re.sub(r"^\S+ \d+:\d+\s+", "", lines[int(r["line"]) - 1])
            self.assertTrue(r["quote"] in t or r["quote"] in lines[int(r["line"]) - 1], r["id"])
        self.assertIn("Bayang", " ".join(r["claim"] for r in rows if r["id"] == "TG06"))
        self.assertTrue(all(r["header"] for r in rows))
if __name__ == "__main__":
    unittest.main()
