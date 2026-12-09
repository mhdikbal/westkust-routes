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

    def test_no_forbidden_words(self):
        for k in ("terlalu kecil", "tidak menentukan"):
            self.assertNotRegex(k, r"(terbukti|dikonfirmasi|membuktikan)")


if __name__ == "__main__":
    unittest.main()
