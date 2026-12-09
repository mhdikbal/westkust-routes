"""Kontrak CD yang memuat jabatan, dibaca manual per dokumen (bukan hitungan otomatis): kutipan ada di baris,
kerajaan dibaca dari header/isi dengan dasar yang tercatat, bentuk 'Siry/Sira Nara' tidak ditautkan.
python3 -B -m unittest tests.test_cd_office_documents_manual -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "cd_office_documents_manual.csv"
COLS = ["id", "doc_id", "header", "polity_reading", "reading_basis", "title", "source_class", "file", "line_start", "line_end", "quote", "role_note"]


def _n(s):
    return re.sub(r"\s+", "", s).replace("­", "").replace("’", "'").lower()


class CdOfficeDocumentsManual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))

    def test_shape_and_values(self):
        self.assertEqual(list(self.rows[0]), COLS)
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        self.assertGreaterEqual(len(self.rows), 25)
        for r in self.rows:
            self.assertIn(r["reading_basis"], {"HEADER", "ISI_KONTRAK", "HEADER_TIDAK_COCOK", "PENGANTAR_EDITOR"}, r["id"])
            self.assertIn(r["source_class"], {"KONTRAK_SEZAMAN", "PENGANTAR_EDITOR"}, r["id"])
            self.assertTrue(r["polity_reading"].strip() and r["role_note"].strip(), r["id"])
            self.assertTrue(r["doc_id"].startswith("CD:CD"), r["id"])
        head = " ".join(COLS).lower()
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, head)

    def test_quotes_at_locator(self):
        for r in self.rows:
            p = ROOT / r["file"]
            if not p.exists():
                self.skipTest(f"korpus tidak ada: {r['file']}")
            L = p.read_text(encoding="utf-8").split("\n")
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(1 <= a <= b <= len(L), r["id"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_siry_nara_forms_never_linked_and_editor_text_labeled(self):
        nara = [r for r in self.rows if "Nara" in r["quote"] or "Narra" in r["quote"]]
        self.assertGreaterEqual(len(nara), 3)
        for r in nara:
            self.assertIn("TIDAK ditautkan", r["role_note"], r["id"])
        self.assertEqual({r["polity_reading"] for r in nara} >= {"Perak", "Indragiri", "Johor"}, True)
        for r in self.rows:
            if r["source_class"] == "PENGANTAR_EDITOR":
                self.assertEqual(r["reading_basis"], "PENGANTAR_EDITOR")
                self.assertIn("bukan dokumen sezaman", r["role_note"])

    def test_known_cases_present(self):
        by = {r["id"]: r for r in self.rows}
        self.assertEqual(by["CM02"]["reading_basis"], "HEADER_TIDAK_COCOK")      # header berkas tidak cocok dengan isi
        self.assertIn("Syahbandar", by["CM22"]["title"])                          # empat jabatan bersama (Perak 1753)
        self.assertIn("juru tulis", by["CM08"]["role_note"])                      # "tommagon" = juru tulis, bukan temenggung kerajaan


if __name__ == "__main__":
    unittest.main()
