"""Gejala hubungan luar Tambo Inderapura (Bagian Tiga, lapisan naskah L435-9371):
himpunan gejala yang belum diuji (bukan bukti), kutipan terverifikasi pada baris naskah,
jangkar tahun terdekat cocok dengan tambo_inderapura_date_anchors.csv, tanpa kata terlarang.
python3 -B -m unittest tests.test_tambo_inderapura_external_relations -v"""
import csv
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
CSV = D / "tambo_inderapura_external_relations.csv"
ANCHORS = D / "tambo_inderapura_date_anchors.csv"
TAMBO = ROOT / "docs" / "TAMBO INDERAPURA_2023.md"

COLS = [
    "id",
    "partner",
    "naskah_page",
    "line_start",
    "line_end",
    "quote",
    "relation_as_stated",
    "nearest_year",
    "distance_lines",
    "cross_result",
    "caveat",
]
PARTNERS = {"ACEH", "JAMBI", "KERINCI", "PAGARUYUNG", "PALEMBANG", "BELANDA", "INGGRIS", "PORTUGIS", "LAIN"}
RELATIONS = {
    "PERKAWINAN",
    "PERANG",
    "PERJANJIAN",
    "UPETI_TOLL",
    "PENGANGKATAN",
    "PERLINDUNGAN",
    "UTUSAN_SURAT",
    "ASAL_USUL",
    "LAIN",
}
CAVEAT_EXACT = "Gejala dari tambo; BUKAN bukti; wajib diuji silang."


def _norm_ws(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


class TamboExternalRelations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        with open(ANCHORS, encoding="utf-8", newline="") as fh:
            cls.anchors = [(int(r["md_line"]), r["year_written"].strip()) for r in csv.DictReader(fh)]

    def test_columns_count_ids_and_order(self):
        self.assertTrue(60 <= len(self.rows) <= 100, f"jumlah baris harus 60-100, dapat {len(self.rows)}")
        self.assertEqual(list(self.rows[0]), COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(COLS).lower())
        expected_ids = [f"HL{i:03d}" for i in range(1, len(self.rows) + 1)]
        self.assertEqual([r["id"] for r in self.rows], expected_ids)
        pages = [int(r["naskah_page"]) if r["naskah_page"] else 0 for r in self.rows]
        self.assertEqual(pages, sorted(pages), "urutan id harus mengikuti urutan halaman naskah")

    def test_vocab_caveat_and_partner_minimums(self):
        counts = Counter()
        for r in self.rows:
            self.assertIn(r["partner"], PARTNERS, r["id"])
            self.assertIn(r["relation_as_stated"], RELATIONS, r["id"])
            self.assertEqual(r["cross_result"], "PERLU_UJI", r["id"])
            self.assertEqual(r["caveat"], CAVEAT_EXACT, r["id"])
            self.assertTrue(r["quote"].strip(), r["id"])
            counts[r["partner"]] += 1
        # Keempat pihak utama (Aceh, Jambi, Kerinci, Pagaruyung) masing-masing tersedia >= 8 baris pada Bagian Tiga.
        for p in ("ACEH", "JAMBI", "KERINCI", "PAGARUYUNG"):
            self.assertGreaterEqual(counts[p], 8, f"{p} harus >= 8 baris, dapat {counts[p]}")

    def test_quotes_in_manuscript_layer_and_naskah_page(self):
        if not TAMBO.exists():
            self.skipTest("naskah tambo tidak ada")
        L = TAMBO.read_text(encoding="utf-8").split("\n")
        rx_page = re.compile(r"/(\d+)/")
        cur = ""
        page_at = {}
        for ln in range(435, 9372):
            m = rx_page.findall(L[ln - 1])
            if m:
                cur = m[-1]
            page_at[ln] = cur

        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(435 <= a <= b <= 9371, (r["id"], a, b))
            seg = _norm_ws(" ".join(L[a - 1:b]))
            self.assertIn(_norm_ws(r["quote"]), seg, f"kutipan tidak cocok: {r['id']} di L{a}-{b}")
            if r["naskah_page"]:
                valid_pages = {page_at[x] for x in range(a, b + 1) if page_at[x]}
                self.assertIn(r["naskah_page"], valid_pages, (r["id"], r["naskah_page"], valid_pages))

    def test_nearest_year_matches_date_anchors(self):
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            dists = []
            for m, yr in self.anchors:
                d = 0 if a <= m <= b else min(abs(m - a), abs(m - b))
                dists.append((d, yr))
            min_d = min(d for d, _ in dists)
            if min_d <= 8:
                tied_years = {yr for d, yr in dists if d == min_d}
                self.assertIn(r["nearest_year"], tied_years, (r["id"], r["nearest_year"], tied_years))
                self.assertEqual(r["distance_lines"], str(min_d), (r["id"], r["distance_lines"], min_d))
            else:
                self.assertEqual(r["nearest_year"], "", r["id"])
                self.assertEqual(r["distance_lines"], "", r["id"])

    def test_no_forbidden_words_or_seed_links(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)", re.I)
        seed_ref = re.compile(r"\b(H:|TITLE:|PLACE:|K:)")
        for r in self.rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")
            self.assertIsNone(seed_ref.search(blob), f"tautan benih dilarang pada {r['id']}: {blob}")


if __name__ == "__main__":
    unittest.main()
