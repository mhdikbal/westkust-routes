"""Bagian 17: uji silang tiga sumber (VOC, UU, Tambo) untuk panglima Padang berjulukan Kecil: lima atribut, kosakata tetap,
kutipan dan lokator pada tiap sel yang dinyatakan, tanpa skor dan tanpa klaim identitas. python3 -B -m unittest tests.test_kecil_panglima_crosstest -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "data" / "research" / "adat_tree" / "kecil_panglima_crosstest.csv"
COLS = ["id", "attribute", "attribute_label", "source", "ref", "stated", "quote", "locator", "attribute_result", "punct_flag", "note", "status", "caveat"]
RES = {"SEJALAN", "BERBEDA", "PERLU_UJI", "TIDAK_ADA_PADANAN"}
EXPECTED = {"A1": "SEJALAN", "A2": "SEJALAN", "A3": "PERLU_UJI", "A4": "PERLU_UJI", "A5": "PERLU_UJI"}


def _n(s):
    s = re.sub(r"//[^/]*//", "", s).replace("|", " ")      # Tambo tercetak sebagai tabel markdown pada sebagian halaman (artefak OCR)
    s = re.sub(r"-{3,}", " ", s)                           # pengecualian sempit: baris pemisah tabel markdown (tiga tanda hubung atau lebih)
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Kecil(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = list(csv.DictReader(open(F, encoding="utf-8")))

    def test_shape(self):
        self.assertEqual(list(self.R[0]), COLS)
        self.assertEqual({(r["attribute"], r["source"]) for r in self.R}, {("A%d" % i, s) for i in range(1, 6) for s in ("VOC", "UU", "TAMBO")})
        self.assertEqual(len(self.R), 15)
        for r in self.R:
            self.assertIn(r["stated"], {"YA", "TIDAK_DITEMUKAN", "BELUM_DICARI"}, r["id"])
            self.assertIn(r["attribute_result"], RES, r["id"])
            self.assertIn(r["punct_flag"], {"", "BERGANTUNG_TANDA_BACA"}, r["id"])
            self.assertEqual(r["status"], "UJI_SILANG_DESKRIPTIF", r["id"])
            self.assertIn("bukan identitas", r["caveat"], r["id"])

    def test_quotes_at_locators(self):
        for r in self.R:
            if r["stated"] == "YA":
                self.assertTrue(r["quote"] and r["locator"], r["id"])
                f, rng = r["locator"].rsplit(":", 1)
                a, b = [int(x) for x in rng.split("-")]
                lines = (ROOT / f).read_text(encoding="utf-8", errors="ignore").split("\n")
                self.assertIn(_n(r["quote"]), _n(" ".join(lines[a - 1:b])), (r["id"], r["locator"]))
            else:
                self.assertEqual((r["quote"], r["locator"]), ("", ""), r["id"])

    def test_result_rules(self):
        by = {}
        for r in self.R:
            by.setdefault(r["attribute"], []).append(r)
        for a, rows in by.items():
            self.assertEqual(len({r["attribute_result"] for r in rows}), 1, a)           # satu hasil per atribut
            res = rows[0]["attribute_result"]
            n = sum(r["stated"] == "YA" for r in rows)
            if res == "SEJALAN":
                self.assertEqual(n, 3, a)                                                  # ketiganya menyatakan
                self.assertFalse(any(r["punct_flag"] for r in rows), a)                    # bergantung tanda baca tidak boleh SEJALAN
            if res == "TIDAK_ADA_PADANAN":
                self.assertEqual(n, 1, a)
            if n < 3:
                self.assertNotEqual(res, "SEJALAN", a)
        self.assertEqual({a: rows[0]["attribute_result"] for a, rows in by.items()}, EXPECTED)

    def test_no_forbidden_words(self):
        t = " ".join(r["note"] + r["caveat"] for r in self.R).lower()
        self.assertNotRegex(t, r"(terbukti|dikonfirmasi|membuktikan|orang yang sama dengan|identik dengan|skor\b|peringkat)")


if __name__ == "__main__":
    unittest.main()
