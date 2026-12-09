"""Bukti jabatan Bendahara Melaka (Sejarah Melayu terj. Leyden 1821; Winstedt 1953): kutipan ada di baris yang dirujuk;
tidak ada klaim bahwa Melaka 'menurunkan' jabatan ke kerajaan lain.
python3 -B -m unittest tests.test_melaka_bendahara_evidence -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "melaka_bendahara_evidence.csv"


def _n(s):
    return re.sub(r"\s", "", s).lower()


class MelakaBendahara(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))

    def test_shape(self):
        self.assertEqual(list(self.rows[0]), ["id", "source", "file", "line_start", "line_end", "quote", "claim"])
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        self.assertGreaterEqual(len(self.rows), 9)

    def test_quotes_at_locator(self):
        for r in self.rows:
            p = ROOT / r["file"]
            if not p.exists():
                self.skipTest(f"korpus tidak ada: {r['file']}")
            L = p.read_text(encoding="utf-8").split("\n")
            a, b = int(r["line_start"]), int(r["line_end"])
            seg = re.sub(r"\s+", " ", " ".join(L[a - 1:b])).replace("- ", "")
            self.assertIn(_n(r["quote"]), _n(seg), r["id"])

    def test_tradition_labeled_and_no_descent_or_identity_claim(self):
        for r in self.rows:
            if "Leyden" in r["source"]:
                self.assertIn("tradisi", r["source"])
            self.assertNotRegex(r["claim"].lower(), r"(menurunkan|diturunkan dari|berasal dari melaka|identik dengan)")
        sri = next(r for r in self.rows if r["id"] == "SM05")
        self.assertIn("BUKAN dasar penautan", sri["claim"])


if __name__ == "__main__":
    unittest.main()
