"""Bagian 15: uji silang delapan gejala antara register VOC dan dua naskah lokal (Tambo Inderapura, UU Adat Lembaga): kosakata tetap, kutipan di kedua sisi,
tanda ketergantungan tanda baca untuk UU, tanpa skor dan tanpa klaim identitas.
python3 -B -m unittest tests.test_crosstest_phenomena -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
COLS = ["id", "gejala", "gejala_label", "naskah", "result", "voc_ref", "voc_quote", "voc_locator", "naskah_ref", "naskah_quote", "naskah_locator", "read_flag", "punct_flag", "searched", "note", "status", "caveat"]
RESULTS = {"SEJALAN", "BERBEDA", "PERLU_UJI", "TIDAK_ADA_PADANAN"}


def _n(s):
    s = re.sub(r"//[^/]*//", "", s)
    s = s.replace("|", " ")      # pengecualian sempit: Tambo tercetak sebagai tabel markdown pada sebagian halaman (artefak OCR); kata dan urutannya tidak diubah
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


def _check(loc, quote, tc):
    if not loc:
        return
    f, rng = loc.rsplit(":", 1)
    a, b = [int(x) for x in rng.split("-")]
    p = ROOT / f
    if p.exists():
        L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
        tc.assertIn(_n(quote), _n(" ".join(L[a - 1:b])), (loc, quote[:50]))


class Crosstest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = list(csv.DictReader(open(D / "crosstest_phenomena.csv", encoding="utf-8")))

    def test_shape_and_coverage(self):
        self.assertEqual(list(self.R[0]), COLS)
        self.assertEqual(len(self.R), 16)
        pairs = {(r["gejala"], r["naskah"]) for r in self.R}
        self.assertEqual(pairs, {("G%d" % i, n) for i in range(1, 9) for n in ("TAMBO", "UU")})
        for r in self.R:
            self.assertIn(r["result"], RESULTS, r["id"])
            self.assertIn(r["read_flag"], {"SUDAH_DIBACA", "BARU"}, r["id"])
            self.assertIn(r["punct_flag"], {"", "BERGANTUNG_TANDA_BACA"}, r["id"])
            self.assertIn(r["searched"], {"YA", "BELUM"}, r["id"])
            self.assertEqual(r["status"], "UJI_SILANG_DESKRIPTIF")

    def test_quotes_on_both_sides(self):
        for r in self.R:
            if r["result"] == "TIDAK_ADA_PADANAN" or r["searched"] == "BELUM":
                self.assertFalse(r["naskah_quote"], r["id"])      # belum dicari atau hasil negatif: tidak ada kutipan naskah
            else:
                self.assertTrue(r["naskah_quote"] and r["naskah_locator"], r["id"])
                _check(r["naskah_locator"], r["naskah_quote"], self)
            self.assertTrue(r["voc_quote"] and r["voc_locator"], r["id"])
            _check(r["voc_locator"], r["voc_quote"], self)

    def test_searched_cells_have_quotes(self):
        for r in self.R:
            if r["searched"] == "YA" and r["result"] != "TIDAK_ADA_PADANAN":
                self.assertTrue(r["naskah_quote"], r["id"])
        self.assertEqual({r["id"] for r in self.R if r["searched"] == "BELUM"}, set())   # Tugas 31A mencari sisi Tambo G4 dan G5
        by = {r["id"]: r for r in self.R}
        self.assertEqual(by["X11"]["result"], "SEJALAN")                    # Tambo L7850: anak cucu Rangkayo Maharaja Kacik menjadi Raja di Padang (Tugas 32)
        self.assertIn("Rangkayo", by["X11"]["naskah_quote"])
        self.assertIn("panglima", by["X07"]["naskah_quote"].lower())       # Tambo L7833: Si Kacik diangkat menjadi panglima (Tugas 32)
        self.assertEqual(by["X07"]["result"], "PERLU_UJI")                  # tanpa pasangan bandaharo pada Tambo
        x10 = [r for r in self.R if r["id"] == "X10"][0]
        self.assertEqual(x10["result"], "PERLU_UJI")                        # judul "dua belas" tetapi daftar 18 nama (Tugas 31B)
        self.assertIn("18 nama", x10["note"])

    def test_rules_of_bagian_15(self):
        for r in self.R:
            if r["punct_flag"] == "BERGANTUNG_TANDA_BACA":
                self.assertEqual(r["result"], "PERLU_UJI", r["id"])
            if r["searched"] == "BELUM":
                self.assertEqual(r["result"], "PERLU_UJI", r["id"])
        t = " ".join(r["note"] + r["caveat"] for r in self.R).lower()
        self.assertNotRegex(t, r"(terbukti|dikonfirmasi|membuktikan|orang yang sama dengan|identik dengan|skor\b|peringkat)")
        self.assertIn("bukan identitas", " ".join(r["caveat"] for r in self.R))


if __name__ == "__main__":
    unittest.main()
