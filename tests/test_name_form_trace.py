"""Bagian 16: pelacakan bentuk nama daftar bernama UU (LST01, LST02) terhadap bentuk nama Padang VOC 1698-1715.
Aturan dikunci SEBELUM penghitungan; kesamaan bentuk bukan identitas. python3 -B -m unittest tests.test_name_form_trace -v"""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.adat_tree import name_form_trace as N  # noqa: E402

D = ROOT / "data" / "research" / "adat_tree"
COLS = ["uu_id", "list_id", "position", "uu_name", "key", "result", "voc_forms", "voc_years", "key_b", "result_b", "voc_forms_b", "status", "caveat"]


class Fold(unittest.TestCase):
    def test_keys(self):
        k = N.key
        self.assertEqual(k("Tuanku Marah Laut Caniago Koto Piliang"), "marah laut")
        self.assertEqual(k("Maralaut"), "marah laut")
        self.assertEqual(k("Mara Laout"), "marah laut")
        self.assertEqual(k("Moara-laout"), "marah laut")
        self.assertEqual(k("Radja d’Ilier"), "raja hilir")
        self.assertEqual(k("Tuanku Rajo di Hilir Caniago Mandaliko"), "raja hilir")
        self.assertEqual(k("Radja Alam Boemi"), "raja alam")
        self.assertEqual(k("radja Alam"), "raja alam")
        self.assertEqual(k("Tuanku Rajo Darat Caniago"), "raja darat")
        self.assertEqual(k("Radja Darad"), "raja darat")
        self.assertEqual(k("Radja Mangsor"), "raja mansur")
        self.assertEqual(k("Tuanku Rajo Mansyur Koto Piliang"), "raja mansur")
        self.assertEqual(k("Maharadja Laut"), "maharaja laut")
        self.assertEqual(k("Tuanku Sultan Ameh Caniago"), "sutan ameh")
        self.assertEqual(k("Radja Jamby"), "raja jambi")

    def test_variant_b_drops_role_words(self):
        kb = N.key_b
        self.assertEqual(kb("Tuanku Bandaharo Rajo di Hilir Caniago"), "raja hilir")
        self.assertEqual(kb("Tuanku Bandaharo Rajo Jambi Koto Piliang"), "raja jambi")
        self.assertEqual(kb("Tuanku Mandahari Hitam Caniago"), None)
        self.assertEqual(kb("Tuanku Marah Laut Caniago Koto Piliang"), "marah laut")
        self.assertEqual(N.key("Tuanku Bandaharo Rajo Johan Caniago"), "bandaharo raja")   # aturan 16 tidak berubah

    def test_too_short_not_counted(self):
        self.assertIsNone(N.key("Tuanku Mansyur Koto Piliang"))
        self.assertIsNone(N.key("Abdul"))


class Result(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = list(csv.DictReader(open(D / "name_form_trace.csv", encoding="utf-8")))

    def test_shape(self):
        self.assertEqual(list(self.R[0]), COLS)
        self.assertEqual(len(self.R), 29)           # LST01 (18) + LST02 (11)
        self.assertEqual({r["list_id"] for r in self.R}, {"LST01", "LST02"})
        for r in self.R:
            self.assertIn(r["result"], {"BENTUK_SAMA", "TIDAK_ADA_BENTUK_SAMA", "TIDAK_DIHITUNG"}, r["uu_id"])
            self.assertEqual(r["status"], "KESAMAAN_BENTUK_BUKAN_IDENTITAS", r["uu_id"])
            self.assertIn("bukan identitas", r["caveat"])
            if r["result"] == "BENTUK_SAMA":
                self.assertTrue(r["voc_forms"] and r["voc_years"], r["uu_id"])
            else:
                self.assertEqual((r["voc_forms"], r["voc_years"]), ("", ""), r["uu_id"])
            self.assertIn(r["result_b"], {"BENTUK_SAMA", "TIDAK_ADA_BENTUK_SAMA", "TIDAK_DIHITUNG"}, r["uu_id"])
            if r["result_b"] == "BENTUK_SAMA":
                self.assertTrue(r["voc_forms_b"], r["uu_id"])
            if r["result"] == "TIDAK_DIHITUNG":
                self.assertEqual(r["key"], "", r["uu_id"])

    def test_matches_recomputation(self):
        """Hasil harus sama dengan perhitungan ulang dari sumber, bukan angka tangan."""
        again = N.run()
        self.assertEqual([tuple(r.values()) for r in self.R], [tuple(r.values()) for r in again])

    def test_no_forbidden_words(self):
        t = " ".join(r["caveat"] for r in self.R).lower()
        self.assertNotRegex(t, r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
