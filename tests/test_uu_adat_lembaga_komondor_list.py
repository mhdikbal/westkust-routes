"""Daftar rentetan komondor pada Undang-Undang Adat Lembaga (Leiden Or. 12.182, salinan Solok 1856,
transliterasi Yulfira Riza 2023; BAB II L206-5058): gejala naskah lokal (bukan bukti), nama fonetis
apa adanya tanpa terjemahan ke bentuk Belanda dan tanpa pencocokan DR/CD.
python3 -B -m unittest tests.test_uu_adat_lembaga_komondor_list -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "uu_adat_lembaga_komondor_list.csv"
SRC = ROOT / "docs" / "UndangAdatLembagaMinang.md"

COLS = [
    "id",
    "folio",
    "line_start",
    "line_end",
    "year_written",
    "name_as_written",
    "quote",
    "relation_to_previous",
    "order_in_text",
    "caveat",
]
CAVEAT_EXACT = "Gejala dari naskah lokal; BUKAN bukti; nama fonetis; wajib diuji silang."


def _norm_ws(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


class UuAdatLembagaKomondorList(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))

    def test_columns_ids_order_and_caveat(self):
        self.assertGreaterEqual(len(self.rows), 40)
        self.assertEqual(list(self.rows[0]), COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(COLS).lower())
        expected_ids = [f"KL{i:03d}" for i in range(1, len(self.rows) + 1)]
        self.assertEqual([r["id"] for r in self.rows], expected_ids)
        self.assertEqual([int(r["order_in_text"]) for r in self.rows], list(range(1, len(self.rows) + 1)))
        starts = [int(r["line_start"]) for r in self.rows]
        self.assertEqual(starts, sorted(starts), "urutan baris harus mengikuti naskah")
        for r in self.rows:
            self.assertRegex(r["folio"], r"^\d+-(recto|verso)$", r["id"])
            self.assertTrue(r["name_as_written"].strip(), r["id"])
            self.assertTrue(r["quote"].strip(), r["id"])
            self.assertTrue(r["relation_to_previous"].strip(), r["id"])
            self.assertEqual(r["caveat"], CAVEAT_EXACT, r["id"])
            if r["year_written"] == "":
                self.assertIn("tanpa angka tahun", r["relation_to_previous"].lower(), r["id"])
            else:
                self.assertRegex(r["year_written"], r"^\d{4}$", r["id"])

    def test_quotes_and_years_verified_in_bab_ii(self):
        if not SRC.exists():
            self.skipTest("berkas UndangAdatLembagaMinang.md tidak ada")
        L = SRC.read_text(encoding="utf-8").split("\n")
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(206 <= a <= b <= 5058, (r["id"], a, b))
            seg = _norm_ws(" ".join(L[a - 1:b]))
            q = _norm_ws(r["quote"])
            self.assertIn(q, seg, f"kutipan tidak cocok: {r['id']} di L{a}-{b}")
            self.assertIn(_norm_ws(r["name_as_written"]).lower(), q.lower(), (r["id"], r["name_as_written"]))
            if r["year_written"]:
                self.assertTrue(
                    r["year_written"] in q or r["year_written"] in seg,
                    f"tahun {r['year_written']} tidak ada pada baris {a}-{b} ({r['id']})",
                )

    def test_no_forbidden_words_or_cross_matching(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)", re.I)
        for r in self.rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")


if __name__ == "__main__":
    unittest.main()
