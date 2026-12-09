"""Uji garis ayah/ibu (docs/metode-hipotesis-jabatan-negara.md Bagian 9): aturan layak, Wilson, ambang tafsir.
python3 -B -m unittest tests.test_title_line_paternal_maternal -v"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import title_line_test as T  # noqa: E402


def row(a, b, term):
    return {"id": "X", "person_a": a, "person_b": b, "term_as_written": term}


class Rules(unittest.TestCase):
    def test_eligibility(self):
        self.assertEqual(T.classify(row("Tuanku Raja Darat", "Tuanku Indo Puro yang Tuo", "Bapak"), set(), {}), ("AYAH", ""))
        self.assertEqual(T.classify(row("Puti Bangka", "Tuanku Indopuro Jayo", "anduang"), set(), {}), ("TIDAK_LAYAK", "person_a tanpa penanda gelar"))
        self.assertEqual(T.classify(row("Tuanku X", "Tuanku Y", "baranak"), set(), {})[0], "TIDAK_LAYAK")
        self.assertEqual(T.classify(row("Tuanku X", "Tuanku Y; Datuk Z", "ayah"), set(), {})[0], "TIDAK_LAYAK")
        self.assertEqual(T.classify(row("Sutan Gempur", "Tuanku Bandaharo", "ayah"), set(), {})[0], "TIDAK_LAYAK")   # Sutan bukan penanda
        self.assertEqual(T.classify(row("Datuk A", "Datuk B", "kemenakan"), set(), {})[0], "IBU")

    def test_excluded_by_audit_and_direction(self):
        r = dict(row("Tuanku X", "Tuanku Y", "ayah"), id="PK1")
        self.assertEqual(T.classify(r, {"PK1"}, {})[0], "TIDAK_LAYAK")
        self.assertEqual(T.classify(r, set(), {"PK1": "TIDAK_JELAS"})[0], "TIDAK_LAYAK")
        self.assertEqual(T.classify(r, set(), {"PK1": "A_ADALAH_TERM_DARI_B"})[0], "AYAH")

    def test_wilson_and_interpretation(self):
        lo, hi = T.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, places=3)
        self.assertAlmostEqual(hi, 0.7634, places=3)
        self.assertIn("terlalu kecil", T.interpret(9, 9))
        self.assertEqual(T.interpret(10, 10), "gejala garis ayah pada sumber ini; perlu uji pada sumber lain")
        self.assertEqual(T.interpret(0, 12), "gejala garis ibu pada sumber ini; perlu uji pada sumber lain")
        self.assertEqual(T.interpret(6, 12), "tidak menentukan")

    def test_no_forbidden_words(self):
        for k in (T.interpret(10, 10), T.interpret(0, 12), T.interpret(6, 12), T.interpret(1, 3)):
            self.assertNotRegex(k.lower(), r"(terbukti|dikonfirmasi|membuktikan)")

    def test_run_on_seed_sources_is_deterministic(self):
        a = T.run("uu")
        self.assertEqual(a, T.run("uu"))
        self.assertEqual(a["n"], a["k"] + a["m"])
        self.assertIn(a["interpretation"].split(";")[0].split(" ")[0], {"sampel", "gejala", "tidak"})


if __name__ == "__main__":
    unittest.main()
