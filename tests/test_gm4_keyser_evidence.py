"""GM IV 1676-1685 tentang Keyser Manicabo, Bayang, Muaro Paneh dan Koto Anau, Sungai Tarab: kutipan harus ada di rentang baris.
Dilewati bila docs/GM tidak ada. python3 -B -m unittest tests.test_gm4_keyser_evidence"""
import csv, re, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
    def test_quotes_in_range_and_editor_notes_labeled(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/gm4_keyser_evidence.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 10)
        p = R / "docs/GM/GeneraleMissiven_4.md"
        if not p.exists():
            self.skipTest("docs/GM tidak ada")
        lines = p.read_text(encoding="utf-8").split("\n")
        norm = lambda s: re.sub(r"\s+", "", s).lower()
        for r in rows:
            self.assertIn(norm(r["quote"]), norm("".join(lines[int(r["line_start"]) - 1:int(r["line_end"])])), r["id"])
        ed = [r for r in rows if "catatan editor" in r["header"]]
        self.assertEqual({r["id"] for r in ed}, {"GK02", "GK04", "GK06", "GK09"})
        self.assertIn("Pandangan editor", [r for r in rows if r["id"] == "GK09"][0]["claim"])
        self.assertIn("Koreksi", [r for r in rows if r["id"] == "GK02"][0]["claim"])            # catatan 2 = Sultan Bayang, bukan raja Minangkabau yang terbelah
        self.assertIn("Sultan Bayang", [r for r in rows if r["id"] == "GK02"][0]["claim"])      # petualang: pendapat editor, berbeda dari Wells
if __name__ == "__main__":
    unittest.main()
