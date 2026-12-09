"""Tugas 7: pemisahan Melaka (Portugis vs VOC) dan evaluasi empat aturan atribusi pada sampel yang sudah dinilai.
python3 -B -m unittest tests.test_office_attribution_rules -v"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "adat_tree"))
import office_cooccurrence as OC  # noqa: E402

D = ROOT / "data" / "research" / "adat_tree"
FORBIDDEN = ("skor", "score", "weight", "bobot", "peringkat")


def _rows(name):
    with open(D / name, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class MelakaSplit(unittest.TestCase):
    def test_variant_boundary(self):
        self.assertEqual(OC.melaka_variant(1600), "Melaka_Portugis")
        self.assertEqual(OC.melaka_variant(1640), "Melaka_Portugis")
        self.assertEqual(OC.melaka_variant(1641), "Melaka_VOC")
        self.assertEqual(OC.melaka_variant(1699), "Melaka_VOC")
        self.assertEqual(OC.melaka_variant(""), "Melaka_tahun_tidak_diketahui")
        self.assertEqual(OC.melaka_variant(None), "Melaka_tahun_tidak_diketahui")

    def test_split_file_contract(self):
        rows = _rows("office_melaka_split.csv")
        self.assertTrue(rows)
        self.assertEqual(list(rows[0]), OC.MELAKA_SPLIT_COLUMNS)
        for h in OC.MELAKA_SPLIT_COLUMNS:
            for bad in FORBIDDEN:
                self.assertNotIn(bad, h.lower())
        for r in rows:
            self.assertEqual(r["polity_win4"], "Melaka")
            self.assertEqual(r["melaka_variant"], OC.melaka_variant(int(r["year"]) if r["year"] else None))
            self.assertTrue(r["quote"].strip())


class RuleEvaluation(unittest.TestCase):
    def test_evaluate_known_values(self):
        sample = [  # penilaian benar/salah/ambigu; polity_assigned dari aturan lama
            dict(file="f", line_no="1", title="Bendahara", polity_assigned="Padang", penilaian="benar", polity_benar_menurut_teks=""),
            dict(file="f", line_no="2", title="Bendahara", polity_assigned="Aceh", penilaian="salah", polity_benar_menurut_teks="Johor"),
            dict(file="f", line_no="3", title="Laksamana", polity_assigned="Aceh", penilaian="salah", polity_benar_menurut_teks="Karawang (Tanjungpura)"),
            dict(file="f", line_no="4", title="Laksamana", polity_assigned="Johor", penilaian="ambigu", polity_benar_menurut_teks=""),
        ]
        by_hit = {("f", 1, "Bendahara"): dict(win2="Padang", win4="Padang", win8="Padang", kepala="tidak_teridentifikasi"),
                  ("f", 2, "Bendahara"): dict(win2="Johor", win4="Aceh", win8="Aceh", kepala="Johor"),
                  ("f", 3, "Laksamana"): dict(win2="tidak_teridentifikasi", win4="Aceh", win8="Aceh", kepala="tidak_teridentifikasi")}
        ev = {r["rule"]: r for r in OC.evaluate_attribution_rules(sample, by_hit)}
        self.assertEqual(set(ev), {"win2", "win4", "win8", "kepala_dokumen"})
        # populasi = 3 hit (ambigu dikecualikan); T = Padang, Johor, luar_daftar -> R = 2
        self.assertEqual(ev["win4"]["n_judged"], "3")
        self.assertEqual(ev["win4"]["n_true_in_list"], "2")
        self.assertEqual((ev["win4"]["n_assigned_in_list"], ev["win4"]["tp"]), ("3", "1"))   # Padang benar; Aceh salah; Aceh (T luar_daftar) salah
        self.assertEqual((ev["win2"]["n_assigned_in_list"], ev["win2"]["tp"]), ("2", "2"))   # Padang, Johor
        self.assertEqual((ev["kepala_dokumen"]["n_assigned_in_list"], ev["kepala_dokumen"]["tp"]), ("1", "1"))
        self.assertEqual(ev["win4"]["label_tafsir"], "tidak_dapat_ditafsirkan")             # A < 5

    def test_rule_eval_file_contract(self):
        rows = _rows("office_attribution_rule_eval.csv")
        self.assertEqual([r["rule"] for r in rows], ["win2", "win4", "win8", "kepala_dokumen"])
        self.assertEqual(list(rows[0]), OC.RULE_EVAL_COLUMNS)
        for h in OC.RULE_EVAL_COLUMNS:
            for bad in FORBIDDEN:
                self.assertNotIn(bad, h.lower())
        for r in rows:
            n, a, tp = int(r["n_judged"]), int(r["n_assigned_in_list"]), int(r["tp"])
            self.assertLessEqual(tp, a)
            self.assertLessEqual(a, n)
            if a:
                lo, hi = OC.wilson_interval(tp, a)
                self.assertAlmostEqual(float(r["precision_wilson_lo"]), lo, places=3)
                self.assertAlmostEqual(float(r["precision_wilson_hi"]), hi, places=3)
            self.assertEqual(r["label_tafsir"] == "tidak_dapat_ditafsirkan", a < 5 or int(r["n_true_in_list"]) < 5)

    def test_cli_help_does_not_write(self):
        before = {p: p.read_bytes() for p in D.glob("office_*.csv")}
        with self.assertRaises(SystemExit):
            OC.main(["--help"])
        self.assertEqual(before, {p: p.read_bytes() for p in D.glob("office_*.csv")})


if __name__ == "__main__":
    unittest.main()
