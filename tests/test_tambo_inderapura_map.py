"""Peta gejala Tambo Inderapura: tabel jangkar tahun dan suksesi cocok dengan naskah; angka pada dokumen dihitung dari tabel;
semua berstatus gejala (bukan bukti); tidak ada penetapan tahun dari angka tambo.
python3 -B -m unittest tests.test_tambo_inderapura_map -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
TAMBO = ROOT / "docs" / "TAMBO INDERAPURA_2023.md"
DOC = (ROOT / "docs" / "peta-gejala-tambo-inderapura.md").read_text(encoding="utf-8")


def _rows(name):
    with open(D / name, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class TamboMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.A = _rows("tambo_inderapura_date_anchors.csv")
        cls.S = _rows("tambo_inderapura_succession_stated.csv")

    def test_columns_and_flags(self):
        self.assertEqual(list(self.A[0]), ["id", "naskah_page", "md_line", "year_written", "calendar_label", "day_month", "quote", "reading", "caveat"])
        self.assertEqual(list(self.S[0]), ["id", "order_of_mention", "naskah_page", "md_line", "quote", "nearest_year", "distance_lines", "caveat"])
        for r in self.A:
            self.assertIn(r["calendar_label"], {"HIJRAH", "MASEHI", "TANPA_LABEL"}, r["id"])
            self.assertEqual(r["reading"], "OTOMATIS_BELUM_DIBACA_MANUAL", r["id"])
            self.assertIn("gejala, bukan bukti", r["caveat"], r["id"])
            self.assertIn(r["year_written"], r["quote"], r["id"])
        for r in self.S:
            self.assertIn("BUKAN kronologi", r["caveat"], r["id"])
        self.assertEqual([int(r["order_of_mention"]) for r in self.S], list(range(1, len(self.S) + 1)))

    def test_quotes_on_tambo_lines_and_only_in_manuscript_layer(self):
        if not TAMBO.exists():
            self.skipTest("naskah tambo tidak ada")
        L = TAMBO.read_text(encoding="utf-8").split("\n")
        for r in self.A + self.S:
            ln = int(r["md_line"])
            self.assertTrue(435 <= ln <= 9371, r["id"])                       # hanya Bagian Tiga (lapisan naskah)
            self.assertIn(re.sub(r"\s+", " ", r["quote"]).strip()[:60], re.sub(r"\s+", " ", L[ln - 1]), r["id"])

    def test_document_numbers_match_tables(self):
        n = len(self.A)
        pages = len({r["naskah_page"] for r in self.A if r["naskah_page"] != ""})
        seq = [(int(r["naskah_page"]), int(r["year_written"])) for r in self.A if r["naskah_page"] != ""]
        inv = sum(1 for a in range(len(seq)) for b in range(a + 1, len(seq)) if seq[b][1] < seq[a][1])
        tot = len(seq) * (len(seq) - 1) // 2
        self.assertIn(f"**{n} penyebutan tahun**", DOC)
        self.assertIn(f"**{pages} dari 303 halaman naskah**", DOC)
        self.assertIn(f"**{round(100 * inv / tot)}% pasangan terbalik**", DOC)
        lab = {k: sum(1 for r in self.A if r["calendar_label"] == k) for k in ("HIJRAH", "MASEHI", "TANPA_LABEL")}
        self.assertIn(f"{lab['HIJRAH']} berlabel \"hijrah\", {lab['MASEHI']} berlabel Masehi/Almasih, dan {lab['TANPA_LABEL']} tanpa label", DOC)
        no_year = sum(1 for r in self.S if not r["nearest_year"])
        self.assertIn(f"{no_year} dari {len(self.S)} tidak memiliki tahun", DOC)
        n1900 = sum(1 for r in self.A if int(r["year_written"]) >= 1900)
        self.assertIn(f"{n1900} penyebutan jatuh pada 1900-1936", DOC)

    def test_hijrah_label_with_masehi_range_numbers_flagged_as_guess(self):
        odd = [r for r in self.A if r["calendar_label"] == "HIJRAH" and 1347 <= int(r["year_written"]) <= 1936]
        self.assertGreaterEqual(len(odd), 5)
        self.assertIn("dugaan dari pola kata, belum dibaca per baris", DOC)

    def test_no_dating_from_tambo_and_no_confirmation_language(self):
        self.assertIn("Jangan menetapkan tahun suatu peristiwa dari angka tambo saja", DOC)
        self.assertIn("bukan bukti", DOC.lower())
        self.assertNotRegex(DOC.lower(), r"\b(terbukti|dikonfirmasi|membuktikan)\b")


if __name__ == "__main__":
    unittest.main()
