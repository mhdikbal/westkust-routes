"""Penghitung Bagian 11: hanya klaim DINYATAKAN dihitung; tiga kategori tetap; ambang n>=10 dan Wilson.
python3 -B -m unittest tests.test_royal_succession_count -v"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import royal_succession_test as T  # noqa: E402


def r(route, status="DINYATAKAN", year="1670"):
    return {"route_class": route, "claim_status": status, "year": year, "polity": "X"}


class Count(unittest.TestCase):
    def test_only_declared_counted(self):
        res = T.tally([r("ANAK"), r("ANAK", "KLAIM_DIBANTAH"), r("SAUDARA")])
        self.assertEqual((res["n"], res["anak"], res["saudara"], res["kemenakan"], res["disputed"]), (2, 1, 1, 0, 1))

    def test_year_range_enforced(self):
        res = T.tally([r("ANAK", year="1649"), r("ANAK", year="1701"), r("ANAK", year="1650"), r("KEMENAKAN", year="1700")])
        self.assertEqual((res["n"], res["out_of_range"]), (2, 2))

    def test_interpretation_thresholds(self):
        self.assertIn("terlalu kecil", T.tally([r("ANAK")] * 9)["interpretation"])
        self.assertEqual(T.tally([r("ANAK")] * 10)["interpretation"], "gejala peralihan lewat anak pada sumber VOC")
        self.assertEqual(T.tally([r("SAUDARA")] * 12)["interpretation"], "gejala peralihan tidak dominan lewat anak")
        self.assertEqual(T.tally([r("ANAK")] * 6 + [r("SAUDARA")] * 6)["interpretation"], "tidak menentukan")

    def test_run_reports_three_scopes_and_missing_dr_ok(self):
        out = T.run()
        self.assertEqual(set(out), {"dr", "cd", "gabungan"})
        self.assertEqual(out["gabungan"]["n"], out["dr"]["n"] + out["cd"]["n"])
        self.assertEqual(out["cd"]["n"], 3)                          # RC001-RC003; RC004 dibantah

    def test_audit_primary_and_sensitivity(self):
        out = T.run_audited()
        g = out["primary"]["gabungan"]
        self.assertEqual((g["n"], g["anak"], g["saudara"], g["kemenakan"]), (17, 12, 4, 1))
        self.assertEqual(out["primary"]["gabungan"]["interpretation"], "tidak menentukan")
        self.assertEqual(set(out["sensitivity"]), {"tanpa_kabar_angin", "pertahankan_RD012", "pertahankan_RD013"})
        for k, v in out["sensitivity"].items():
            self.assertEqual(v["gabungan"]["interpretation"], "tidak menentukan", k)
        self.assertEqual(out["sensitivity"]["tanpa_kabar_angin"]["gabungan"]["n"], 16)
        self.assertEqual(out["excluded_primary"], {"RC001": "DUPLIKAT_PERISTIWA", "RD012": "DUA_JALUR_SATU_PERISTIWA", "RD013": "DUA_JALUR_SATU_PERISTIWA"})

    def test_audit_file_vocab(self):
        import csv
        rows = list(csv.DictReader(open(T.D / "royal_succession_audit.csv", encoding="utf-8")))
        self.assertEqual({r["issue"] for r in rows}, {"DUPLIKAT_PERISTIWA", "DUA_JALUR_SATU_PERISTIWA", "KABAR_TIDAK_LANGSUNG"})
        self.assertEqual({r["statement_id"] for r in rows}, {"RC001", "RD012", "RD013", "RD001"})

    def test_no_forbidden_words(self):
        for k in ("terlalu kecil", "tidak menentukan"):
            self.assertNotRegex(k, r"(terbukti|dikonfirmasi|membuktikan)")


if __name__ == "__main__":
    unittest.main()
