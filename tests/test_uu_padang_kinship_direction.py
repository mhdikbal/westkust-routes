"""Pembacaan arah untuk 13 pernyataan kekerabatan Padang pada Undang-Undang Adat Lembaga:
arah dibaca hanya dari tata bahasa kalimat naskah, tanpa tafsir adat; himpunan gejala, bukan bukti.
python3 -B -m unittest tests.test_uu_padang_kinship_direction -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
CSV = D / "uu_padang_kinship_direction.csv"
STMT = D / "uu_padang_kinship_statements.csv"
SRC = ROOT / "docs" / "UndangAdatLembagaMinang.md"

COLS = [
    "id",
    "statement_id",
    "direction",
    "direction_basis",
    "sentence_quote",
    "line_start",
    "line_end",
    "status",
    "caveat",
]
EXPECTED_STATEMENTS = [
    "PK004",
    "PK006",
    "PK016",
    "PK034",
    "PK041",
    "PK044",
    "PK045",
    "PK049",
    "PK050",
    "PK053",
    "PK054",
    "PK059",
    "PK062",
]
DIRECTIONS = {"A_ADALAH_TERM_DARI_B", "B_ADALAH_TERM_DARI_A", "TIDAK_JELAS"}
CAVEAT_EXACT = "Arah dibaca dari satu kalimat naskah; himpunan gejala, bukan bukti."


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("\u00ad", "")).strip()


class UuPadangKinshipDirection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        with open(STMT, encoding="utf-8", newline="") as fh:
            cls.stmts = {r["id"]: r for r in csv.DictReader(fh)}

    def test_exact_13_rows_columns_and_vocab(self):
        self.assertEqual(len(self.rows), 13)
        self.assertEqual(list(self.rows[0]), COLS)
        self.assertEqual([r["statement_id"] for r in self.rows], EXPECTED_STATEMENTS)
        self.assertEqual(len({r["id"] for r in self.rows}), 13)
        for r in self.rows:
            self.assertIn(r["statement_id"], self.stmts, r["id"])
            self.assertIn(r["direction"], DIRECTIONS, r["id"])
            self.assertTrue(r["direction_basis"].strip(), r["id"])
            self.assertTrue(r["sentence_quote"].strip(), r["id"])
            self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI", r["id"])
            self.assertEqual(r["caveat"], CAVEAT_EXACT, r["id"])

    def test_sentence_quotes_verified_at_locator(self):
        if not SRC.exists():
            self.skipTest("berkas UndangAdatLembagaMinang.md tidak ada")
        L = SRC.read_text(encoding="utf-8").split("\n")
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(4375 <= a <= b <= 4560, (r["id"], a, b))
            seg = _norm(" ".join(L[a - 1:b]))
            self.assertIn(_norm(r["sentence_quote"]), seg, f"kutipan tidak cocok: {r['id']} ({r['statement_id']}) di L{a}-{b}")

    def test_no_forbidden_words(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan)", re.I)
        for r in self.rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")


if __name__ == "__main__":
    unittest.main()
