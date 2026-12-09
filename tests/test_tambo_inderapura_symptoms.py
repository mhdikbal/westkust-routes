"""Tambo Inderapura sebagai himpunan gejala (bukan bukti): kutipan ada pada naskah, status selalu gejala belum terkonfirmasi,
hasil uji silang berkosakata tetap, tidak ada klaim identitas atau pembenaran tanpa uji.
python3 -B -m unittest tests.test_tambo_inderapura_symptoms -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "tambo_inderapura_symptoms.csv"
COLS = ["id", "tambo_file", "line_start", "line_end", "quote", "symptom_type", "status", "cross_source", "cross_result", "note", "caveat"]
RES = {"PERLU_UJI", "BERBEDA", "SEJALAN", "TIDAK_ADA_PADANAN"}


def _n(s):
    return re.sub(r"\s+", "", s).lower()


class TamboSymptoms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        cls.by = {r["id"]: r for r in cls.rows}

    def test_shape_and_status(self):
        self.assertEqual(list(self.rows[0]), COLS)
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        for r in self.rows:
            self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI", r["id"])        # tidak ada baris yang dinyatakan terkonfirmasi
            self.assertIn(r["cross_result"], RES, r["id"])
            self.assertIn("BUKAN bukti", r["caveat"], r["id"])
            self.assertTrue(r["cross_source"].strip() and r["note"].strip(), r["id"])
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(COLS))

    def test_quotes_at_locator(self):
        p = ROOT / self.rows[0]["tambo_file"]
        if not p.exists():
            self.skipTest("naskah tambo tidak ada")
        L = p.read_text(encoding="utf-8").split("\n")
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_no_confirmation_language_and_name_resemblance_not_proof(self):
        for r in self.rows:
            self.assertNotRegex((r["note"]).lower(), r"(terbukti|dikonfirmasi|membuktikan|adalah orang yang sama|identik dengan)", r["id"])
        self.assertIn("kemiripan nama bukan bukti", self.by["TG01"]["note"])
        self.assertEqual(self.by["TG02"]["cross_result"], "BERBEDA")                    # asal Solok/Sungai Pagu vs Limou/Bieringh
        self.assertIn("belum menghubungkan ke Sillida", self.by["TG03"]["note"])         # Sinaro Selayo bukan Siry Nara Sillida
        self.assertIn("tidak ada dasar menautkan", self.by["TG11"]["note"])


if __name__ == "__main__":
    unittest.main()
