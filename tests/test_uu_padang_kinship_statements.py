"""Pernyataan kekerabatan silsilah Padang pada Undang-Undang Adat Lembaga (docs/UndangAdatLembagaMinang.md,
sekitar baris 4380-4560): himpunan gejala (bukan bukti), kutipan terverifikasi setelah mengabaikan
soft-hyphen, kosakata term_class tetap, tanpa kata terlarang.
python3 -B -m unittest tests.test_uu_padang_kinship_statements -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "uu_padang_kinship_statements.csv"
SRC = ROOT / "docs" / "UndangAdatLembagaMinang.md"

COLS = [
    "id",
    "line_start",
    "line_end",
    "person_a",
    "person_b",
    "term_as_written",
    "term_class",
    "quote",
    "status",
    "caveat",
    "note",
]
TERM_CLASSES = {"mande", "ninik", "kemenakan", "sumando", "baranak", "anak", "istri", "lainnya"}


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("\u00ad", "")).strip()


class UuPadangKinshipStatements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))

    def test_columns_ids_vocab_and_status(self):
        self.assertGreaterEqual(len(self.rows), 40)
        self.assertEqual(list(self.rows[0]), COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(COLS).lower())
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(set(ids)), len(ids))
        starts = [int(r["line_start"]) for r in self.rows]
        self.assertEqual(starts, sorted(starts), "baris harus berurutan menurut naskah")
        for r in self.rows:
            self.assertRegex(r["id"], r"^PK\d{3}[a-c]?$", r["id"])
            self.assertIn(r["term_class"], TERM_CLASSES, r["id"])
            self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI", r["id"])
            self.assertTrue(r["person_a"].strip() and r["person_b"].strip(), r["id"])
            self.assertTrue(r["term_as_written"].strip() and r["quote"].strip(), r["id"])
            self.assertIn("BUKAN bukti", r["caveat"], r["id"])

    def test_pk020_split_and_pk010_resolved(self):
        by_id = {r["id"]: r for r in self.rows}
        # PK020 dipecah menjadi PK020a, PK020b, PK020c dengan lokator dan kutipan yang sama;
        # baris PK020 dipertahankan agar rujukan audit KA15 pada uu_padang_kinship_audit.csv tetap valid.
        self.assertIn("PK020", by_id)
        self.assertIn("PK020a", by_id["PK020"]["note"])
        expected_children = [
            ("PK020a", "Cahaya Nilam"),
            ("PK020b", "Cahaya Gilang"),
            ("PK020c", "Abdul Gani"),
        ]
        for cid, child_name in expected_children:
            self.assertIn(cid, by_id, cid)
            r = by_id[cid]
            self.assertEqual(r["person_a"], by_id["PK020"]["person_a"], cid)
            self.assertEqual(r["person_b"], child_name, cid)
            self.assertNotIn(";", r["person_b"], cid)
            self.assertEqual(r["line_start"], by_id["PK020"]["line_start"], cid)
            self.assertEqual(r["line_end"], by_id["PK020"]["line_end"], cid)
            self.assertEqual(r["quote"], by_id["PK020"]["quote"], cid)
            self.assertEqual(r["term_as_written"], by_id["PK020"]["term_as_written"], cid)
            self.assertEqual(r["term_class"], "mande", cid)
        # PK010: tidak dihapus, term_class diubah ke lainnya dengan alasan di kolom note.
        self.assertIn("PK010", by_id)
        self.assertEqual(by_id["PK010"]["term_class"], "lainnya")
        self.assertTrue(by_id["PK010"]["note"].strip())
        self.assertIn("tidak menyatakan", by_id["PK010"]["note"].lower())

    def test_quotes_at_locator_ignoring_soft_hyphen(self):
        if not SRC.exists():
            self.skipTest("berkas UndangAdatLembagaMinang.md tidak ada")
        L = SRC.read_text(encoding="utf-8").split("\n")
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(4375 <= a <= b <= 4560, (r["id"], a, b))
            seg = _norm(" ".join(L[a - 1:b]))
            self.assertIn(_norm(r["quote"]), seg, f"kutipan tidak cocok: {r['id']} di L{a}-{b}")

    def test_no_forbidden_words(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)", re.I)
        for r in self.rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")


if __name__ == "__main__":
    unittest.main()
