"""Baris Vogel: Radja Carbou sebagai utusan ke Sapoelo Boabandaers dan sumpah di Poelo Chinco (1687)."""
import csv, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOGEL = ROOT / "docs" / "bsb10468472.txt"


def _n(t):
    return re.sub(r"[\W_]+", "", t.lower())


class VogelCarbou1687(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = list(csv.DictReader(open(ROOT / "data/research/linimasa_events.csv", encoding="utf-8")))
        cls.rows = [r for r in rows if r["source_document"] == "buku-vogel-1690" and "radja-carbouw" in r["tags"].split("|")]

    def test_row_present(self):
        self.assertEqual(len(self.rows), 1)
        r = self.rows[0]
        self.assertEqual(r["year"], "1687")
        self.assertEqual(r["book_page"], "410-412")
        self.assertIn("eksonim", r["notes"])
        self.assertIn("Banda X", r["notes"])
        self.assertIn("docs/bsb10468472.txt baris 14555-14604", r["notes"])
        self.assertNotIn("HTR_UNCHECKED", r["notes"])

    @unittest.skipUnless(VOGEL.exists(), "docs/bsb10468472.txt tidak ada")
    def test_quotes_verbatim_in_vogel(self):
        src = _n(VOGEL.read_text(encoding="utf-8"))
        for part in self.rows[0]["text_asli"].split(" ... "):
            self.assertIn(_n(part), src)


if __name__ == "__main__":
    unittest.main()
