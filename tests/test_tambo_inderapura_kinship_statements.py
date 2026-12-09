"""Pernyataan kekerabatan antar pemegang gelar dari Tambo Inderapura (baris 435-9371):
kedua pihak menyandang penanda gelar Bagian 9 butir 1, arah dibaca hanya dari tata bahasa kalimat,
kutipan terverifikasi pada lokator naskah, tanpa kata terlarang; himpunan gejala, bukan bukti.
python3 -B -m unittest tests.test_tambo_inderapura_kinship_statements -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
CSV = D / "tambo_inderapura_kinship_statements.csv"
TAMBO = ROOT / "docs" / "TAMBO INDERAPURA_2023.md"

COLS = [
    "id",
    "line_start",
    "line_end",
    "person_a",
    "person_b",
    "term_as_written",
    "term_class",
    "direction",
    "quote",
    "status",
    "caveat",
]
TERM_CLASSES = {"ayah", "mande", "anak", "baranak", "kemenakan", "sumando", "saudara", "lainnya"}
DIRECTIONS = {"A_ADALAH_TERM_DARI_B", "B_ADALAH_TERM_DARI_A", "TIDAK_JELAS"}
CAVEAT_EXACT = "Pernyataan tambo adalah gejala; belum terkonfirmasi dan bukan bukti identitas."
TITLE_MARKER_RE = re.compile(
    r"\b(bergelar|tuanku|datuk|datuak|bandaharo|panglimo|raja|maharaja|imam|pendito|bagindo)\b|maharaja|diraja",
    re.I,
)


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("\u00ad", "")).strip()


class TamboInderapuraKinshipStatements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))

    def test_columns_ids_vocab_titles_and_status(self):
        self.assertGreater(len(self.rows), 0)
        self.assertEqual(list(self.rows[0]), COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(COLS).lower())
        expected_ids = [f"TK{i:03d}" for i in range(1, len(self.rows) + 1)]
        self.assertEqual([r["id"] for r in self.rows], expected_ids)
        for r in self.rows:
            self.assertTrue(r["person_a"].strip(), r["id"])
            self.assertTrue(r["person_b"].strip(), r["id"])
            self.assertNotIn(";", r["person_b"], f"person_b harus satu nama saja: {r['id']}")
            self.assertIsNotNone(TITLE_MARKER_RE.search(r["person_a"]), f"person_a tanpa penanda gelar: {r['id']} ({r['person_a']})")
            self.assertIsNotNone(TITLE_MARKER_RE.search(r["person_b"]), f"person_b tanpa penanda gelar: {r['id']} ({r['person_b']})")
            self.assertTrue(r["term_as_written"].strip(), r["id"])
            self.assertIn(r["term_class"], TERM_CLASSES, r["id"])
            self.assertIn(r["direction"], DIRECTIONS, r["id"])
            self.assertTrue(r["quote"].strip(), r["id"])
            self.assertIn(_norm(r["term_as_written"]).lower(), _norm(r["quote"]).lower(), r["id"])
            self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI", r["id"])
            self.assertEqual(r["caveat"], CAVEAT_EXACT, r["id"])

    def test_quotes_at_locator_in_manuscript_layer(self):
        if not TAMBO.exists():
            self.skipTest("berkas TAMBO INDERAPURA_2023.md tidak ada")
        L = TAMBO.read_text(encoding="utf-8").split("\n")
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(435 <= a <= b <= 9371, (r["id"], a, b))
            seg = _norm(" ".join(L[a - 1:b]))
            self.assertIn(_norm(r["quote"]), seg, f"kutipan tidak cocok: {r['id']} di L{a}-{b}")

    def test_no_forbidden_words(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan)", re.I)
        for r in self.rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")


if __name__ == "__main__":
    unittest.main()
